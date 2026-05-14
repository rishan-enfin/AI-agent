# app/api/routes/matcher.py

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.schemas.matcher import MatchRequest, MatchResponse, RankRequest
from app.repositories.resume_repo import get_resume_by_id
from app.repositories.job_repo import get_job_by_id
from app.services.matcher_service import (
    calculate_resume_job_match,
    rank_resumes_for_job,
)

router = APIRouter()


@router.post(
    "/match",
    response_model=MatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Match a resume against a job description"
)
def match_resume_to_job(
    payload: MatchRequest,
    db: Session = Depends(get_database)
):
    """
    Compare one resume with one job.

    Flow:
    1. Fetch resume
    2. Fetch job
    3. Run AI + rules scoring
    4. Return score + missing skills
    """

    resume = get_resume_by_id(db, payload.resume_id)
    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    job = get_job_by_id(db, payload.job_id)
    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    result = calculate_resume_job_match(
        resume_text=resume.raw_text,
        resume_skills=resume.skills,
        job_text=job.description,
        job_skills=job.skills,
    )

    return MatchResponse(
        resume_id=resume.id,
        job_id=job.id,
        match_score=result["match_score"],
        semantic_score=result["semantic_score"],
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
        summary=result["summary"],
    )


@router.post(
    "/rank",
    summary="Rank multiple resumes for one job"
)
def rank_resumes(
    payload: RankRequest,
    db: Session = Depends(get_database)
):
    """
    Input:
    - job_id
    - list of resume_ids

    Output:
    - ranked candidates by score
    """

    job = get_job_by_id(db, payload.job_id)
    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    ranked = rank_resumes_for_job(
        db=db,
        job=job,
        resume_ids=payload.resume_ids
    )

    return {
        "job_id": job.id,
        "job_title": job.title,
        "count": len(ranked),
        "ranked_candidates": ranked
    }


@router.get(
    "/health",
    summary="Matcher route health check"
)
def matcher_health():
    return {
        "service": "matcher",
        "status": "healthy"
    }