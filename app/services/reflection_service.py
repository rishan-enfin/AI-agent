import json
import logging
from typing import Dict, Optional

from openai import OpenAI

from app.core.config import settings
from app.services.retry_service import retry_with_backoff

logger = logging.getLogger(__name__)

_openai_client: Optional[OpenAI] = None


def _get_openai_client() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client

REFLECTION_PROMPT = """You are a quality evaluator for an AI recruitment assistant.

Evaluate this response on three dimensions (1-10 each):
1. Completeness: Does it fully answer the user's question?
2. Accuracy: Are the data points and conclusions correct based on the tool results?
3. Helpfulness: Is the response actionable and clearly presented?

Return ONLY JSON:
{
  "completeness": <1-10>,
  "accuracy": <1-10>,
  "helpfulness": <1-10>,
  "overall": <1-10>,
  "critique": "<specific improvement suggestion or 'none'>"
}
"""


@retry_with_backoff(
    max_retries=2,
    base_delay=0.5,
    max_delay=5.0,
    retryable_exceptions=(Exception,),
    circuit_breaker_name="openai_reflection",
)
def _call_reflection_llm(messages):
    return _get_openai_client().chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        response_format={"type": "json_object"},
        messages=messages,
    )


def evaluate_response(
    user_message: str,
    agent_reply: str,
    tool_results_summary: str,
) -> Optional[Dict]:
    try:
        response = _call_reflection_llm(
            [
                {"role": "system", "content": REFLECTION_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"User asked: {user_message}\n\n"
                        f"Tool data available: {tool_results_summary[:2000]}\n\n"
                        f"Agent responded: {agent_reply}"
                    ),
                },
            ]
        )

        result = json.loads(response.choices[0].message.content)
        logger.info(
            "Reflection score: %s/10 | Critique: %s",
            result.get("overall"),
            result.get("critique", "none"),
        )
        return result

    except Exception as exc:
        logger.warning("Reflection failed: %s", exc)
        return None


IMPROVEMENT_PROMPT = """The quality evaluator found issues with your previous response.

Critique: {critique}
Scores: completeness={completeness}, accuracy={accuracy}, helpfulness={helpfulness}

Please provide an improved response that addresses the critique.
Keep the same data — just improve how you present and explain it."""


def build_improvement_instruction(evaluation: Dict) -> str:
    return IMPROVEMENT_PROMPT.format(
        critique=evaluation.get("critique", ""),
        completeness=evaluation.get("completeness", "?"),
        accuracy=evaluation.get("accuracy", "?"),
        helpfulness=evaluation.get("helpfulness", "?"),
    )
