
# app/api/routes/jobs.py

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.schemas.job import JobCreate, JobResponse
from app.services.job_service import create_job_record
from app.repositories.job_repo import (
    get_job_by_id,
    get_all_jobs,
)

router = APIRouter()


@router.post(
    "/create",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new job description"
)
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_database)
):
    """
    Create a job posting.

    Flow:
    1. Receive title + description
    2. Extract relevant skills
    3. Save job to DB
    """

    job = create_job_record(
        db=db,
        title=payload.title,
        description=payload.description
    )

    return JobResponse(
        id=job.id,
        title=job.title,
        description=job.description,
        skills=job.skills,
        message="Job created successfully"
    )


@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Get job by ID"
)
def get_job(
    job_id: int,
    db: Session = Depends(get_database)
):
    job = get_job_by_id(db, job_id)

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return JobResponse(
        id=job.id,
        title=job.title,
        description=job.description,
        skills=job.skills,
        message="Job fetched successfully"
    )


@router.get(
    "/",
    summary="List all jobs"
)
def list_jobs(
    db: Session = Depends(get_database)
):
    jobs = get_all_jobs(db)

    return {
        "count": len(jobs),
        "items": jobs
    }


@router.delete(
    "/{job_id}",
    summary="Delete a job"
)
def delete_job(
    job_id: int,
    db: Session = Depends(get_database)
):
    from app.repositories.job_repo import delete_job_by_id

    deleted = delete_job_by_id(db, job_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return {
        "message": "Job deleted successfully"
    }
