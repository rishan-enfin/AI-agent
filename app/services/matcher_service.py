
# app/services/matcher_service.py

import logging
from typing import List, Dict

from sqlalchemy.orm import Session

from app.repositories.resume_repo import get_resume_by_id
from app.services.embedding_service import semantic_similarity
from app.services.cache_service import get_cached_match, set_cached_match

logger = logging.getLogger(__name__)


def calculate_resume_job_match(
    resume_text: str,
    resume_skills: List[str],
    job_text: str,
    job_skills: List[str],
) -> Dict:
    cached = get_cached_match(resume_text, job_text)
    if cached is not None:
        return cached

    resume_set = {skill.lower() for skill in resume_skills}
    job_set = {skill.lower() for skill in job_skills}

    matched = sorted(
        [skill for skill in job_skills if skill.lower() in resume_set]
    )

    missing = sorted(
        [skill for skill in job_skills if skill.lower() not in resume_set]
    )

    if len(job_set) == 0:
        skill_score = 0.0
    else:
        skill_score = (len(matched) / len(job_set)) * 100

    semantic_score = semantic_similarity(text_1=resume_text, text_2=job_text)

    final_score = round(
        (skill_score * 0.60) + (semantic_score * 0.40), 2
    )

    if final_score >= 80:
        summary = "Excellent match"
    elif final_score >= 65:
        summary = "Strong match"
    elif final_score >= 50:
        summary = "Moderate match"
    else:
        summary = "Low match"

    result = {
        "match_score": final_score,
        "semantic_score": semantic_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "summary": summary,
    }

    set_cached_match(resume_text, job_text, result)
    return result


def rank_resumes_for_job(
    db: Session,
    job,
    resume_ids: List[int]
) -> List[Dict]:
    """
    Rank multiple resumes for one job.
    """

    ranked_results = []

    for resume_id in resume_ids:
        resume = get_resume_by_id(db, resume_id)

        if not resume:
            continue

        result = calculate_resume_job_match(
            resume_text=resume.raw_text,
            resume_skills=resume.skills,
            job_text=job.description,
            job_skills=job.skills,
        )

        ranked_results.append(
            {
                "resume_id": resume.id,
                "filename": resume.filename,
                "score": result["match_score"],
                "matched_skills": result["matched_skills"],
                "summary": result["summary"],
            }
        )

    ranked_results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return ranked_results
