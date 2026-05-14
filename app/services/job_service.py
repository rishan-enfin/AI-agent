from sqlalchemy.orm import Session

from app.repositories.job_repo import create_job
from app.utils.skills import extract_skills


def create_job_record(
    db: Session,
    title: str,
    description: str
):
    skills = extract_skills(description)

    return create_job(
        db=db,
        title=title,
        description=description,
        skills=skills
    )