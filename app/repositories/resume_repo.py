# app/repositories/resume_repo.py

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.resume import Resume


def create_resume(
    db: Session,
    filename: str,
    raw_text: str,
    skills: List[str],
    email: Optional[str] = None
) -> Resume:
    """
    Create and save a new resume record.
    """

    resume = Resume(
        filename=filename,
        raw_text=raw_text,
        skills=skills,
        email=email
    )

    db.add(resume)
    db.commit()
    db.refresh(resume)

    return resume


def get_resume_by_id(
    db: Session,
    resume_id: int
) -> Optional[Resume]:
    """
    Fetch one resume by primary key.
    """

    return (
        db.query(Resume)
        .filter(Resume.id == resume_id)
        .first()
    )


def get_resume_by_email(
    db: Session,
    email: str
) -> Optional[Resume]:
    """
    Fetch one resume by email.
    """

    return (
        db.query(Resume)
        .filter(Resume.email == email)
        .first()
    )


def get_all_resumes(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[Resume]:
    """
    Fetch all resumes with pagination.
    """

    return (
        db.query(Resume)
        .offset(skip)
        .limit(limit)
        .all()
    )


def delete_resume_by_id(
    db: Session,
    resume_id: int
) -> bool:
    """
    Delete a resume by ID.
    Returns True if deleted.
    """

    resume = get_resume_by_id(db, resume_id)

    if not resume:
        return False

    db.delete(resume)
    db.commit()

    return True


def update_resume_skills(
    db: Session,
    resume_id: int,
    skills: List[str]
) -> Optional[Resume]:
    """
    Update extracted skills for a resume.
    """

    resume = get_resume_by_id(db, resume_id)

    if not resume:
        return None

    resume.skills = skills

    db.commit()
    db.refresh(resume)

    return resume

def delete_resume(db: Session, resume: Resume):
    db.delete(resume)
    db.commit()
