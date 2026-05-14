
# app/services/llm_parser.py

import json
import logging
import re
from typing import Any, Dict, List
from pathlib import Path

from openai import OpenAI
from app.core.config import settings
from app.services.cache_service import get_cached_skills, set_cached_skills
from app.services.retry_service import retry_with_backoff

logger = logging.getLogger(__name__)

# --- Credit tracking (same as before) ---
CREDITS_FILE = Path("/home/rishan/Ai agent/credits.json")
INITIAL_CREDITS = 1000.0
COST_PER_1K_TOKENS = 0.002

_credits_balance = None

def _load_credits() -> float:
    global _credits_balance
    if _credits_balance is not None:
        return _credits_balance
    if CREDITS_FILE.exists():
        try:
            data = json.loads(CREDITS_FILE.read_text())
            _credits_balance = float(data.get("balance", INITIAL_CREDITS))
        except Exception:
            _credits_balance = INITIAL_CREDITS
    else:
        _credits_balance = INITIAL_CREDITS
    return _credits_balance

def _save_credits(balance: float):
    global _credits_balance
    _credits_balance = balance
    CREDITS_FILE.write_text(json.dumps({"balance": balance}))

def get_credit_balance() -> float:
    return _load_credits()

def _deduct_credits(amount: float):
    balance = _load_credits()
    new_balance = max(0.0, balance - amount)
    _save_credits(new_balance)
    return new_balance


# --- LLM parsing (prompt → filters) --- (same as before, keep it)


def get_openai_client():
    """
    Create client at runtime, not import time.
    """
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def parse_prompt(prompt: str) -> Dict[str, Any]:
    try:
        result = _parse_with_llm(prompt)
        return _validate_result(result, prompt)

    except Exception as exc:
        logger.warning(
            "LLM parser failed. Falling back to regex parser: %s",
            str(exc)
        )

        fallback = _fallback_regex_parser(prompt)
        return _validate_result(fallback, prompt)


@retry_with_backoff(
    max_retries=2,
    base_delay=1.0,
    max_delay=10.0,
    retryable_exceptions=(Exception,),
    circuit_breaker_name="openai_parser",
)
def _parse_with_llm(prompt: str) -> Dict[str, Any]:
    client = get_openai_client()

    system_prompt = """
You are an expert hiring assistant.

Extract structured candidate search filters.

Return ONLY JSON:

{
  "skills": [],
  "min_experience": null,
  "location": null,
  "limit": 10,
  "sort_by": "score_desc"
}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        timeout=15,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
    )

    return _log_usage_and_return(response)


def _extract_skills_with_llm(resume_text: str) -> List[str]:
    cached = get_cached_skills(resume_text)
    if cached is not None:
        return cached

    client = get_openai_client()

    system_prompt = """
Extract all professional/technical skills from the given resume text.
Return ONLY a JSON array of skill names (strings).
Example: ["Python", "React", "AWS", "Agile"]
Include programming languages, frameworks, tools, platforms, methodologies, and soft skills if relevant.
Normalize to common names (e.g., "JavaScript" not "JS", "React" not "React.js").
Do NOT include generic words like "Design", "Experience", "Education".
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        timeout=20,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"Extract skills from this resume:\n\n{resume_text[:6000]}"
            }
        ]
    )

    # Log usage and deduct credits, get parsed JSON
    parsed = _log_usage_and_return(response)

    # LLM might return either a list or an object with 'skills' key
    skills_list = []
    if isinstance(parsed, list):
        skills_list = parsed
    elif isinstance(parsed, dict):
        # Try to find skills array in common fields
        for key in ("skills", "technologies", "tech_stack", "skill_names"):
            if key in parsed and isinstance(parsed[key], list):
                skills_list = parsed[key]
                break
        # If dict values are all strings, maybe the whole object is the skill list?
        if not skills_list and all(isinstance(v, str) for v in parsed.values()):
            skills_list = list(parsed.values())

    cleaned = []
    for s in skills_list:
        if isinstance(s, str):
            s_clean = s.strip().title()
            if s_clean and s_clean not in cleaned:
                cleaned.append(s_clean)

    set_cached_skills(resume_text, cleaned)
    return cleaned


def _log_usage_and_return(response) -> Any:
    """Extract usage, log tokens+cost, deduct credits, return parsed content."""
    usage = response.usage
    prompt_tokens = usage.prompt_tokens
    completion_tokens = usage.completion_tokens
    total_tokens = usage.total_tokens

    # Cost rates for gpt-4o-mini (adjust per your OpenAI pricing)
    input_rate = 0.15   # $0.15 per 1M input tokens
    output_rate = 0.60  # $0.60 per 1M output tokens

    input_cost = (prompt_tokens / 1_000_000) * input_rate
    output_cost = (completion_tokens / 1_000_000) * output_rate
    total_cost = input_cost + output_cost

    new_balance = _deduct_credits(total_cost)

    print(
        f"\n[LLM Usage] Prompt tokens: {prompt_tokens}, "
        f"Completion tokens: {completion_tokens}, Total: {total_tokens}"
    )
    print(
        f"[LLM Usage] Cost: ${total_cost:.6f} | "
        f"Credits remaining: ${new_balance:.2f}\n"
    )

    return json.loads(response.choices[0].message.content)


# --- Keep existing parse_prompt wrapper ---



def _validate_result(data: Dict[str, Any], prompt: str):
    return {
        "raw_prompt": prompt,
        "skills": data.get("skills", []),
        "min_experience": data.get("min_experience"),
        "location": data.get("location"),
        "limit": data.get("limit", 10),
        "sort_by": data.get("sort_by", "score_desc")
    }


def _fallback_regex_parser(prompt: str):
    return {
        "skills": [],
        "min_experience": None,
        "location": None,
        "limit": 10,
        "sort_by": "score_desc"
    }
