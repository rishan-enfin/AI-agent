from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.repositories.resume_repo import create_resume, get_resume_by_email,delete_resume
from app.models.resume import Resume

def create_resume_record(
    db: Session,
    filename: str,
    raw_text: str,
    skills: list[str],
    email: str | None = None
):
    """
    Create resume only if email does not already exist.
    """

    # IMPORTANT: block upload if email missing
    if not email:
        raise ValueError("Email not found in resume")

    # check duplicate email
    existing_resume = get_resume_by_email(db, email)

    if existing_resume:
        raise ValueError(f"Resume already exists for email '{email}'")

    try:
        return create_resume(
            db=db,
            filename=filename,
            raw_text=raw_text,
            skills=skills,
            email=email
        )

    except IntegrityError:
        db.rollback()
        raise ValueError(f"Resume already exists for email '{email}'")

def get_resume_by_id(db: Session, resume_id: int):
    return db.query(Resume).filter(Resume.id == resume_id).first()

def delete_resume_by_id(db: Session, resume_id: int) -> bool:
    """
    Delete resume if exists
    """

    resume = get_resume_by_id(db, resume_id)

    if not resume:
        return False

    delete_resume(db, resume)
    return True