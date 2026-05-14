import json
import logging
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.models.job import Job
from app.repositories.candidate_repo import search_candidates
from app.services.matcher_service import (
    calculate_resume_job_match,
    rank_resumes_for_job,
)
from app.repositories.job_repo import get_job_by_id, get_all_jobs
from app.repositories.resume_repo import get_resume_by_id, get_all_resumes
from app.repositories.memory_repo import (
    save_memory,
    recall_memories,
    get_unread_insights,
)
from app.services.retry_service import retry_with_backoff

logger = logging.getLogger(__name__)

TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_candidates",
            "description": "Search resumes/candidates. Filter by skills, experience, location.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skills": {"type": "array", "items": {"type": "string"}, "description": "Skills to filter by"},
                    "min_experience": {"type": "integer", "description": "Minimum years of experience"},
                    "location": {"type": "string", "description": "Location filter"},
                    "limit": {"type": "integer", "description": "Max results (default 10)"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_all_jobs",
            "description": "List all job postings with titles, skills, and descriptions.",
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer", "description": "Max jobs (default 20)"}},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_job_details",
            "description": "Get full details of a job posting by ID.",
            "parameters": {
                "type": "object",
                "properties": {"job_id": {"type": "integer", "description": "The job ID"}},
                "required": ["job_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_resume_details",
            "description": "Get full details of a resume/candidate by ID.",
            "parameters": {
                "type": "object",
                "properties": {"resume_id": {"type": "integer", "description": "The resume ID"}},
                "required": ["resume_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "match_resume_to_job",
            "description": "Calculate match score between a resume and job. Returns skill match, semantic similarity, matched/missing skills.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resume_id": {"type": "integer", "description": "The resume ID"},
                    "job_id": {"type": "integer", "description": "The job ID"},
                },
                "required": ["resume_id", "job_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rank_candidates_for_job",
            "description": "Rank multiple resumes against a job. Returns candidates sorted by score.",
            "parameters": {
                "type": "object",
                "properties": {
                    "job_id": {"type": "integer", "description": "The job ID"},
                    "resume_ids": {"type": "array", "items": {"type": "integer"}, "description": "Resume IDs to rank"},
                },
                "required": ["job_id", "resume_ids"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_dashboard_stats",
            "description": "Get overall statistics: total resumes, jobs, unique skills, possible matches.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_preference",
            "description": "Save a learned preference or fact about the recruiter for future conversations. Use this when you notice a pattern in what the user cares about.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["preference", "fact", "pattern"],
                        "description": "Type of memory: preference (what user likes), fact (about their org), pattern (recurring behavior)",
                    },
                    "content": {"type": "string", "description": "The preference or fact to remember"},
                },
                "required": ["category", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_preferences",
            "description": "Recall saved preferences and facts about the recruiter. Use at the start of complex tasks to personalize your approach.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["preference", "fact", "pattern"],
                        "description": "Filter by category (optional)",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_proactive_insights",
            "description": "Get recent proactive insights generated by the system (auto-match results, recommendations). Check this when the user asks about new matches or notifications.",
            "parameters": {
                "type": "object",
                "properties": {"limit": {"type": "integer", "description": "Max insights (default 10)"}},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_goal_plan",
            "description": "Create a structured multi-step plan for a complex recruitment goal. Use this when the user gives a high-level objective like 'fill the Senior Dev role' or 'find the best team for project X'. Returns a plan with ordered steps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "goal": {"type": "string", "description": "The high-level recruitment goal"},
                    "context": {"type": "string", "description": "Any additional context (job ID, constraints, etc)"},
                },
                "required": ["goal"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_confirmation",
            "description": (
                "Request explicit user confirmation before executing a high-impact action. "
                "Use BEFORE: deleting any data, bulk operations on many records, "
                "overwriting saved preferences. Do NOT call the destructive action until "
                "the user confirms in a follow-up message."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "Short label of the intended action"},
                    "reason": {"type": "string", "description": "Why this needs user approval"},
                    "impact": {"type": "string", "description": "What happens if confirmed"},
                },
                "required": ["action", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_clarification",
            "description": (
                "Ask the user to clarify ambiguous intent before proceeding. "
                "Use when: multiple entities match a vague description, the scope "
                "of a request is unclear, or you need a specific ID the user has not provided. "
                "Provide concrete options whenever possible."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "What you need the user to clarify"},
                    "options": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Concrete choices the user can pick from (optional)",
                    },
                },
                "required": ["question"],
            },
        },
    },
]


def execute_tool(db: Session, name: str, arguments: Dict[str, Any]) -> str:
    try:
        result = _EXECUTORS[name](db, arguments)
        return json.dumps(result, default=str)
    except KeyError:
        return json.dumps({"error": f"Unknown tool: {name}"})
    except Exception as exc:
        logger.exception("Tool execution failed: %s", name)
        return json.dumps({
            "error": str(exc),
            "tool": name,
            "recoverable": True,
            "suggestion": "The tool encountered an error. You may try again or use a different approach.",
        })


def _exec_search_candidates(db: Session, args: Dict) -> Any:
    candidates = search_candidates(
        db=db, skills=args.get("skills"), min_experience=args.get("min_experience"),
        location=args.get("location"), limit=args.get("limit", 10), sort_by="score_desc",
    )
    return {"count": len(candidates), "candidates": candidates}


def _exec_list_all_jobs(db: Session, args: Dict) -> Any:
    jobs = get_all_jobs(db, skip=0, limit=args.get("limit", 20))
    return {"count": len(jobs), "jobs": [
        {"id": j.id, "title": j.title, "skills": j.skills, "description": j.description[:200]}
        for j in jobs
    ]}


def _exec_get_job_details(db: Session, args: Dict) -> Any:
    job = get_job_by_id(db, args["job_id"])
    if not job:
        return {"error": f"Job {args['job_id']} not found"}
    return {"id": job.id, "title": job.title, "description": job.description, "skills": job.skills}


def _exec_get_resume_details(db: Session, args: Dict) -> Any:
    resume = get_resume_by_id(db, args["resume_id"])
    if not resume:
        return {"error": f"Resume {args['resume_id']} not found"}
    return {"id": resume.id, "filename": resume.filename, "email": resume.email,
            "skills": resume.skills, "raw_text": resume.raw_text[:2000]}


def _exec_match_resume_to_job(db: Session, args: Dict) -> Any:
    resume = get_resume_by_id(db, args["resume_id"])
    job = get_job_by_id(db, args["job_id"])
    if not resume:
        return {"error": f"Resume {args['resume_id']} not found"}
    if not job:
        return {"error": f"Job {args['job_id']} not found"}
    result = calculate_resume_job_match(
        resume_text=resume.raw_text, resume_skills=resume.skills,
        job_text=job.description, job_skills=job.skills,
    )
    result["resume_filename"] = resume.filename
    result["job_title"] = job.title
    return result


def _exec_rank_candidates(db: Session, args: Dict) -> Any:
    job = get_job_by_id(db, args["job_id"])
    if not job:
        return {"error": f"Job {args['job_id']} not found"}
    ranked = rank_resumes_for_job(db=db, job=job, resume_ids=args["resume_ids"])
    return {"job_title": job.title, "count": len(ranked), "ranked_candidates": ranked}


def _exec_get_dashboard_stats(db: Session, args: Dict) -> Any:
    resumes = get_all_resumes(db)
    jobs = get_all_jobs(db)
    all_skills = set()
    for r in resumes:
        if r.skills:
            all_skills.update(s.lower() for s in r.skills)
    return {"total_resumes": len(resumes), "total_jobs": len(jobs),
            "unique_skills": len(all_skills), "possible_matches": len(resumes) * len(jobs)}


def _exec_save_preference(db: Session, args: Dict) -> Any:
    mem = save_memory(db, category=args["category"], content=args["content"])
    return {"saved": True, "memory_id": mem.id, "message": f"Remembered: {args['content'][:100]}"}


def _exec_recall_preferences(db: Session, args: Dict) -> Any:
    memories = recall_memories(db, category=args.get("category"), limit=20)
    return {"count": len(memories), "memories": [
        {"id": m.id, "category": m.category, "content": m.content, "relevance": m.relevance_score}
        for m in memories
    ]}


def _exec_get_proactive_insights(db: Session, args: Dict) -> Any:
    insights = get_unread_insights(db, limit=args.get("limit", 10))
    return {"count": len(insights), "insights": [
        {"id": i.id, "type": i.insight_type, "title": i.title, "content": i.content,
         "score": i.score, "resume_id": i.resume_id, "job_id": i.job_id}
        for i in insights
    ]}


@retry_with_backoff(
    max_retries=2,
    base_delay=1.0,
    max_delay=10.0,
    retryable_exceptions=(Exception,),
    circuit_breaker_name="openai_planner",
)
def _call_planner_llm(client, messages):
    return client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=messages,
    )


def _exec_create_goal_plan(db: Session, args: Dict) -> Any:
    from app.services.agent_service import _get_openai_client

    stats = _exec_get_dashboard_stats(db, {})

    response = _call_planner_llm(
        _get_openai_client(),
        [
            {"role": "system", "content": (
                "You are a recruitment planning expert. Create a structured execution plan. "
                "Return JSON: {\"goal\": \"\", \"steps\": [{\"step\": 1, \"action\": \"\", "
                "\"tool_to_use\": \"\", \"details\": \"\"}], \"success_criteria\": \"\"}"
            )},
            {"role": "user", "content": (
                f"Goal: {args['goal']}\n"
                f"Context: {args.get('context', 'none')}\n"
                f"System stats: {json.dumps(stats)}\n"
                "Available tools: search_candidates, list_all_jobs, get_job_details, "
                "get_resume_details, match_resume_to_job, rank_candidates_for_job"
            )},
        ],
    )
    plan = json.loads(response.choices[0].message.content)
    return plan


def _exec_request_confirmation(db: Session, args: Dict) -> Any:
    return {
        "type": "confirmation",
        "action": args["action"],
        "reason": args["reason"],
        "impact": args.get("impact", ""),
        "status": "awaiting_user_response",
        "instruction": "STOP. Present this confirmation to the user and wait for their response.",
    }


def _exec_request_clarification(db: Session, args: Dict) -> Any:
    return {
        "type": "clarification",
        "question": args["question"],
        "options": args.get("options", []),
        "status": "awaiting_user_response",
        "instruction": "STOP. Present these options to the user and wait for their choice.",
    }


HITL_TOOLS = frozenset({"request_confirmation", "request_clarification"})

_EXECUTORS = {
    "search_candidates": _exec_search_candidates,
    "list_all_jobs": _exec_list_all_jobs,
    "get_job_details": _exec_get_job_details,
    "get_resume_details": _exec_get_resume_details,
    "match_resume_to_job": _exec_match_resume_to_job,
    "rank_candidates_for_job": _exec_rank_candidates,
    "get_dashboard_stats": _exec_get_dashboard_stats,
    "save_preference": _exec_save_preference,
    "recall_preferences": _exec_recall_preferences,
    "get_proactive_insights": _exec_get_proactive_insights,
    "create_goal_plan": _exec_create_goal_plan,
    "request_confirmation": _exec_request_confirmation,
    "request_clarification": _exec_request_clarification,
}
