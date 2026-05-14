
# app/repositories/job_repo.py

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.job import Job


def create_job(
    db: Session,
    title: str,
    description: str,
    skills: List[str]
) -> Job:
    """
    Create and save a new job record.
    """

    job = Job(
        title=title,
        description=description,
        skills=skills
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    return job


def get_job_by_id(
    db: Session,
    job_id: int
) -> Optional[Job]:
    """
    Fetch one job by primary key.
    """

    return (
        db.query(Job)
        .filter(Job.id == job_id)
        .first()
    )


def get_all_jobs(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[Job]:
    """
    Fetch all jobs with pagination.
    """

    return (
        db.query(Job)
        .order_by(Job.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def update_job(
    db: Session,
    job_id: int,
    title: str | None = None,
    description: str | None = None,
    skills: List[str] | None = None
) -> Optional[Job]:
    """
    Update job fields.
    """

    job = get_job_by_id(db, job_id)

    if not job:
        return None

    if title is not None:
        job.title = title

    if description is not None:
        job.description = description

    if skills is not None:
        job.skills = skills

    db.commit()
    db.refresh(job)

    return job


def delete_job_by_id(
    db: Session,
    job_id: int
) -> bool:
    """
    Delete a job by ID.
    Returns True if deleted.
    """

    job = get_job_by_id(db, job_id)

    if not job:
        return False

    db.delete(job)
    db.commit()

    return True
