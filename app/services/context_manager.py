# app/services/context_manager.py

import logging
from typing import Dict, List, Optional

from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

SUMMARIZE_THRESHOLD = 20
KEEP_RECENT = 10

_openai_client: Optional[OpenAI] = None


def _get_client() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client


_SUMMARY_SYSTEM = (
    "Summarize this conversation concisely. Focus on:\n"
    "1. Key decisions made\n"
    "2. Important data points discussed (candidate names, job IDs, scores)\n"
    "3. User preferences expressed\n"
    "4. Actions taken and their outcomes\n\n"
    "Keep the summary under 500 words. Be factual, not conversational."
)


def maybe_compress_history(messages: List[Dict]) -> List[Dict]:
    system_msgs = [m for m in messages if m.get("role") == "system"]
    non_system = [m for m in messages if m.get("role") != "system"]

    if len(non_system) <= SUMMARIZE_THRESHOLD:
        return messages

    older = non_system[:-KEEP_RECENT]
    recent = non_system[-KEEP_RECENT:]

    summary = _summarize_messages(older)
    if not summary:
        return messages

    logger.info(
        "Compressed %d messages into summary, keeping %d recent",
        len(older),
        len(recent),
    )

    compressed = list(system_msgs)
    compressed.append(
        {
            "role": "system",
            "content": f"## Conversation Summary (earlier messages)\n{summary}",
        }
    )
    compressed.extend(recent)
    return compressed


def _summarize_messages(messages: List[Dict]) -> Optional[str]:
    try:
        conversation_text = "\n".join(
            f"{m.get('role', 'unknown')}: {m.get('content', '')[:300]}"
            for m in messages
            if m.get("content")
        )

        if not conversation_text.strip():
            return None

        response = _get_client().chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            max_tokens=600,
            messages=[
                {"role": "system", "content": _SUMMARY_SYSTEM},
                {"role": "user", "content": conversation_text[:4000]},
            ],
        )
        return response.choices[0].message.content

    except Exception as exc:
        logger.warning("Context summarization failed: %s", exc)
        return None
