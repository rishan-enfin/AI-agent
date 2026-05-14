import json
import logging
from typing import Dict, Generator, List, Optional

from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.config import settings
from app.services.agent_tools import TOOL_DEFINITIONS, HITL_TOOLS, execute_tool
from app.services.reflection_service import evaluate_response, build_improvement_instruction
from app.services.guardrails_service import (
    validate_input,
    sanitize_output,
    SAFETY_SYSTEM_PREFIX,
)
from app.services.context_manager import maybe_compress_history
from app.services.retry_service import retry_with_backoff
from app.repositories.chat_repo import (
    create_session,
    get_session,
    add_message,
    get_messages,
)
from app.repositories.memory_repo import get_all_memories

logger = logging.getLogger(__name__)

MAX_TOOL_ITERATIONS = 6
REFLECTION_THRESHOLD = 7

_openai_client: Optional[OpenAI] = None


def _get_openai_client() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client

SYSTEM_PROMPT = """{safety_prefix}You are a fully autonomous AI recruitment agent for a Resume Matcher platform.

You have access to 13 tools: search, match, rank, view details, dashboard stats,
save/recall preferences, proactive insights, goal plans, and human-in-the-loop controls.

## Autonomy Guidelines
- Use tools proactively to look up real data. Never fabricate details.
- For complex goals ("fill this role", "build a shortlist"), use create_goal_plan first,
  then execute each step using the appropriate tools.
- Proactively save preferences when you notice what the recruiter cares about.
- Check proactive insights when relevant — the system auto-matches new resumes to jobs.
- Recall preferences at the start of complex tasks to personalize your approach.
- Break complex requests into steps: gather data, analyze, synthesize.
- When presenting results, include scores, matched skills, and actionable recommendations.

## Human-in-the-Loop Guidelines
- Use request_confirmation BEFORE any irreversible or high-impact action:
  deleting data, overwriting saved preferences, bulk operations on many records.
- Use request_clarification when the user's intent is genuinely ambiguous:
  multiple entities match a vague description, unclear scope, missing required IDs.
- Do NOT over-ask. Simple searches, lookups, single matches proceed without interruption.
- After calling either tool, STOP and present the situation clearly. Wait for the user
  to respond before taking the action. Never proceed without their explicit answer.
- If the user declines, acknowledge gracefully and suggest alternatives.

## Memory Guidelines
- Save a preference when the user repeatedly asks for the same type of candidate.
- Save a fact when the user tells you about their team, company, or hiring priorities.
- Save a pattern when you notice recurring search criteria.
- Recall memories to personalize suggestions without asking the user to repeat themselves.

## Planning Guidelines
- For high-level goals, create a plan first, then execute it step by step.
- After executing a plan, summarize what you did and the outcome.
- If a plan step fails, adapt and try an alternative approach.

{memory_context}
"""


def _build_memory_context(db: Session) -> str:
    memories = get_all_memories(db, limit=30)
    if not memories:
        return ""

    lines = ["## Remembered Context (from previous sessions)"]
    for m in memories:
        lines.append(f"- [{m.category}] {m.content}")
    return "\n".join(lines)


def _build_openai_messages(
    history: list, user_message: str, memory_context: str
) -> List[Dict]:
    system = SYSTEM_PROMPT.replace(
        "{memory_context}", memory_context
    ).replace("{safety_prefix}", SAFETY_SYSTEM_PREFIX)
    messages = [{"role": "system", "content": system}]

    for msg in history:
        entry: Dict = {"role": msg.role}
        if msg.role == "tool":
            entry["content"] = msg.content or ""
            entry["tool_call_id"] = msg.tool_call_id or ""
        elif msg.role == "assistant" and msg.tool_calls:
            entry["content"] = msg.content or ""
            entry["tool_calls"] = msg.tool_calls
        else:
            entry["content"] = msg.content or ""
        messages.append(entry)

    messages.append({"role": "user", "content": user_message})
    return maybe_compress_history(messages)


@retry_with_backoff(
    max_retries=3,
    base_delay=1.0,
    max_delay=15.0,
    retryable_exceptions=(Exception,),
    circuit_breaker_name="openai_agent",
)
def _call_openai(messages: List[Dict]) -> object:
    return _get_openai_client().chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.1,
        messages=messages,
        tools=TOOL_DEFINITIONS,
        tool_choice="auto",
    )


@retry_with_backoff(
    max_retries=2,
    base_delay=1.0,
    max_delay=10.0,
    retryable_exceptions=(Exception,),
    circuit_breaker_name="openai_agent_stream",
)
def _call_openai_stream(messages: List[Dict]):
    return _get_openai_client().chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.1,
        messages=messages,
        tools=TOOL_DEFINITIONS,
        tool_choice="auto",
        stream=True,
    )


def _run_tool_loop(
    db: Session, sid: str, messages: List[Dict]
) -> tuple:
    tools_used: List[str] = []
    tool_results_summary: List[str] = []
    pending_action: Optional[Dict] = None

    for _iteration in range(MAX_TOOL_ITERATIONS):
        response = _call_openai(messages)
        choice = response.choices[0]

        if choice.finish_reason == "tool_calls" or choice.message.tool_calls:
            assistant_content = choice.message.content or ""
            raw_tool_calls = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in choice.message.tool_calls
            ]

            add_message(db, sid, role="assistant", content=assistant_content, tool_calls=raw_tool_calls)
            messages.append({"role": "assistant", "content": assistant_content, "tool_calls": raw_tool_calls})

            for tc in choice.message.tool_calls:
                fn_name = tc.function.name
                fn_args = json.loads(tc.function.arguments)
                tools_used.append(fn_name)

                logger.info("Agent calling tool: %s(%s)", fn_name, fn_args)
                tool_result = execute_tool(db, fn_name, fn_args)
                tool_results_summary.append(f"{fn_name}: {tool_result[:500]}")

                if fn_name in HITL_TOOLS:
                    pending_action = json.loads(tool_result)

                add_message(db, sid, role="tool", content=tool_result, tool_call_id=tc.id, name=fn_name)
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": tool_result})
            continue

        final_reply = choice.message.content or ""
        return final_reply, tools_used, tool_results_summary, messages, pending_action

    return None, tools_used, tool_results_summary, messages, pending_action


def _reflect_and_improve(
    db: Session,
    sid: str,
    user_message: str,
    initial_reply: str,
    tool_results_summary: List[str],
    messages: List[Dict],
) -> tuple:
    evaluation = evaluate_response(
        user_message=user_message,
        agent_reply=initial_reply,
        tool_results_summary="\n".join(tool_results_summary),
    )

    if not evaluation:
        return initial_reply, None

    overall_score = evaluation.get("overall", 10)

    if overall_score >= REFLECTION_THRESHOLD:
        return initial_reply, evaluation

    logger.info("Reflection triggered improvement (score: %s)", overall_score)

    improvement = build_improvement_instruction(evaluation)
    messages.append({"role": "assistant", "content": initial_reply})
    messages.append({"role": "user", "content": improvement})

    response = _call_openai(messages)
    improved_reply = response.choices[0].message.content or initial_reply

    add_message(db, sid, role="assistant", content=improved_reply)

    return improved_reply, evaluation


def run_agent(
    db: Session,
    user_message: str,
    session_id: Optional[str] = None,
) -> Dict:
    is_valid, error_msg = validate_input(user_message)
    if not is_valid:
        return {
            "session_id": session_id or "",
            "reply": f"I can't process that message: {error_msg}",
            "tools_used": [],
            "reflection": None,
            "pending_action": None,
        }

    if session_id:
        session = get_session(db, session_id)
        if not session:
            session = create_session(db, title=user_message[:80])
    else:
        session = create_session(db, title=user_message[:80])

    sid = session.session_id
    history = get_messages(db, sid, limit=50)

    add_message(db, sid, role="user", content=user_message)

    memory_context = _build_memory_context(db)
    messages = _build_openai_messages(history, user_message, memory_context)

    final_reply, tools_used, tool_results_summary, messages, pending_action = _run_tool_loop(
        db, sid, messages,
    )

    if final_reply is None:
        fallback = "I've reached the maximum steps. Here's what I found based on the tools I used."
        add_message(db, sid, role="assistant", content=fallback)
        return {
            "session_id": sid,
            "reply": fallback,
            "tools_used": list(set(tools_used)),
            "reflection": None,
            "pending_action": None,
        }

    if tools_used and not pending_action:
        improved_reply, evaluation = _reflect_and_improve(
            db, sid, user_message, final_reply, tool_results_summary, messages,
        )
    else:
        improved_reply, evaluation = final_reply, None

    improved_reply = sanitize_output(improved_reply)

    if improved_reply == final_reply:
        add_message(db, sid, role="assistant", content=final_reply)

    return {
        "session_id": sid,
        "reply": improved_reply,
        "tools_used": list(set(tools_used)),
        "reflection": evaluation,
        "pending_action": pending_action,
    }


def _accumulate_tool_call_deltas(
    tool_calls_map: Dict[int, Dict], delta_tool_calls: list
) -> None:
    for tc_delta in delta_tool_calls:
        idx = tc_delta.index
        if idx not in tool_calls_map:
            tool_calls_map[idx] = {"id": "", "name": "", "arguments": ""}
        if tc_delta.id:
            tool_calls_map[idx]["id"] = tc_delta.id
        if tc_delta.function:
            if tc_delta.function.name:
                tool_calls_map[idx]["name"] = tc_delta.function.name
            if tc_delta.function.arguments:
                tool_calls_map[idx]["arguments"] += tc_delta.function.arguments


def run_agent_stream(
    db: Session,
    user_message: str,
    session_id: Optional[str] = None,
) -> Generator[Dict, None, None]:
    is_valid, error_msg = validate_input(user_message)
    if not is_valid:
        yield {"event": "error", "data": {"message": f"Input rejected: {error_msg}"}}
        return

    if session_id:
        session = get_session(db, session_id)
        if not session:
            session = create_session(db, title=user_message[:80])
    else:
        session = create_session(db, title=user_message[:80])

    sid = session.session_id
    history = get_messages(db, sid, limit=50)
    add_message(db, sid, role="user", content=user_message)

    memory_context = _build_memory_context(db)
    messages = _build_openai_messages(history, user_message, memory_context)

    yield {"event": "session", "data": {"session_id": sid}}

    tools_used: List[str] = []
    pending_action: Optional[Dict] = None
    final_content = ""

    for _iteration in range(MAX_TOOL_ITERATIONS):
        stream = _call_openai_stream(messages)

        content_parts: List[str] = []
        tool_calls_map: Dict[int, Dict] = {}

        for chunk in stream:
            choice = chunk.choices[0]
            delta = choice.delta

            if delta.content:
                content_parts.append(delta.content)
                yield {"event": "token", "data": {"text": delta.content}}

            if delta.tool_calls:
                _accumulate_tool_call_deltas(tool_calls_map, delta.tool_calls)

        accumulated = "".join(content_parts)

        if not tool_calls_map:
            final_content = accumulated
            break

        raw_tool_calls = [
            {"id": tc["id"], "type": "function",
             "function": {"name": tc["name"], "arguments": tc["arguments"]}}
            for tc in tool_calls_map.values()
        ]

        add_message(db, sid, role="assistant", content=accumulated, tool_calls=raw_tool_calls)
        messages.append({"role": "assistant", "content": accumulated, "tool_calls": raw_tool_calls})

        for tc_data in tool_calls_map.values():
            fn_name = tc_data["name"]
            fn_args = json.loads(tc_data["arguments"])
            tools_used.append(fn_name)

            yield {"event": "status", "data": {"text": f"Using {fn_name}..."}}
            logger.info("Agent stream tool: %s(%s)", fn_name, fn_args)

            tool_result = execute_tool(db, fn_name, fn_args)

            if fn_name in HITL_TOOLS:
                pending_action = json.loads(tool_result)

            add_message(db, sid, role="tool", content=tool_result, tool_call_id=tc_data["id"], name=fn_name)
            messages.append({"role": "tool", "tool_call_id": tc_data["id"], "content": tool_result})

    if not final_content:
        final_content = "I've reached the maximum steps. Here's what I found so far."
        yield {"event": "token", "data": {"text": final_content}}

    final_content = sanitize_output(final_content)
    add_message(db, sid, role="assistant", content=final_content)
    yield {"event": "tools_used", "data": {"tools": list(set(tools_used))}}
    if pending_action:
        yield {"event": "pending_action", "data": pending_action}
    yield {"event": "done", "data": {"session_id": sid}}
