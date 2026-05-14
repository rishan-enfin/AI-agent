import logging
from typing import List, Dict

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.models.job import Job
from app.repositories.job_repo import get_all_jobs
from app.repositories.memory_repo import create_insight
from app.services.matcher_service import calculate_resume_job_match

logger = logging.getLogger(__name__)

STRONG_MATCH_THRESHOLD = 65.0


def auto_match_resume_to_jobs(db: Session, resume: Resume) -> List[Dict]:
    jobs = get_all_jobs(db)
    if not jobs:
        return []

    strong_matches = []

    for job in jobs:
        try:
            result = calculate_resume_job_match(
                resume_text=resume.raw_text or "",
                resume_skills=resume.skills or [],
                job_text=job.description,
                job_skills=job.skills,
            )

            if result["match_score"] >= STRONG_MATCH_THRESHOLD:
                match_data = {
                    "job_id": job.id,
                    "job_title": job.title,
                    "score": result["match_score"],
                    "matched_skills": result["matched_skills"],
                    "missing_skills": result["missing_skills"],
                    "summary": result["summary"],
                }
                strong_matches.append(match_data)

                create_insight(
                    db=db,
                    insight_type="auto_match",
                    resume_id=resume.id,
                    job_id=job.id,
                    title=f"{resume.filename} matches {job.title} ({result['match_score']}%)",
                    content=(
                        f"Auto-match detected: {resume.filename} scores "
                        f"{result['match_score']}% against {job.title}. "
                        f"Matched skills: {', '.join(result['matched_skills'])}. "
                        f"Missing: {', '.join(result['missing_skills'])}."
                    ),
                    score=result["match_score"],
                )

        except Exception as exc:
            logger.warning(
                "Auto-match failed for resume %s vs job %s: %s",
                resume.id,
                job.id,
                exc,
            )

    if strong_matches:
        logger.info(
            "Proactive matching: %s has %d strong matches (>=%s%%)",
            resume.filename,
            len(strong_matches),
            STRONG_MATCH_THRESHOLD,
        )

    return strong_matches


def auto_match_job_to_resumes(db: Session, job: Job) -> List[Dict]:
    from app.repositories.resume_repo import get_all_resumes

    resumes = get_all_resumes(db)
    if not resumes:
        return []

    strong_matches = []

    for resume in resumes:
        try:
            result = calculate_resume_job_match(
                resume_text=resume.raw_text or "",
                resume_skills=resume.skills or [],
                job_text=job.description,
                job_skills=job.skills,
            )

            if result["match_score"] >= STRONG_MATCH_THRESHOLD:
                match_data = {
                    "resume_id": resume.id,
                    "filename": resume.filename,
                    "score": result["match_score"],
                    "summary": result["summary"],
                }
                strong_matches.append(match_data)

                create_insight(
                    db=db,
                    insight_type="auto_match",
                    resume_id=resume.id,
                    job_id=job.id,
                    title=f"{resume.filename} matches {job.title} ({result['match_score']}%)",
                    content=(
                        f"Auto-match: {resume.filename} scores "
                        f"{result['match_score']}% for {job.title}."
                    ),
                    score=result["match_score"],
                )

        except Exception as exc:
            logger.warning("Auto-match failed: %s", exc)

    return strong_matches
