
# app/api/routes/resume.py

import logging
import threading

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.core.database import SessionLocal
from app.schemas.resume import ResumeResponse
from app.services.parser_service import parse_resume_file
from app.services.resume_service import create_resume_record, delete_resume_by_id
from app.services.proactive_service import auto_match_resume_to_jobs
from app.repositories.resume_repo import get_resume_by_id

logger = logging.getLogger(__name__)


def _run_proactive_match_background(resume_id: int) -> None:
    db = SessionLocal()
    try:
        resume = get_resume_by_id(db, resume_id)
        if resume:
            auto_match_resume_to_jobs(db, resume)
    except Exception as exc:
        logger.warning("Background proactive matching failed: %s", exc)
    finally:
        db.close()

router = APIRouter()


@router.post(
    "/upload",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and parse a resume"
)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_database)
):
    """
    Upload PDF / DOCX resume.

    Flow:
    1. Read file
    2. Extract text
    3. Detect skills
    4. Save to DB
    """

    if not file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    file_bytes = await file.read()

    parsed_data = parse_resume_file(
        filename=file.filename,
        file_bytes=file_bytes
    )

    try:
        resume = create_resume_record(
            db=db,
            filename=file.filename,
            raw_text=parsed_data["text"],
            skills=parsed_data["skills"],
            email=parsed_data.get("email")
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )

    threading.Thread(
        target=_run_proactive_match_background,
        args=(resume.id,),
        daemon=True,
    ).start()

    return ResumeResponse(
        id=resume.id,
        filename=resume.filename,
        skills=resume.skills,
        message="Resume uploaded successfully"
    )


@router.get(
    "/{resume_id}",
    response_model=ResumeResponse,
    summary="Get resume by ID"
)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_database)
):
    resume = get_resume_by_id(db, resume_id)

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    return ResumeResponse(
        id=resume.id,   
        filename=resume.filename,
        skills=resume.skills,
        message="Resume fetched successfully"
    )


@router.get(
    "/",
    summary="List all resumes"
)
def list_resumes(
    db: Session = Depends(get_database)
):
    from app.repositories.resume_repo import get_all_resumes

    data = get_all_resumes(db)

    return {
        "count": len(data),
        "items": data
    }

@router.delete(
    "/{resume_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a resume by ID"
)
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_database)
):
    """
    Delete resume using ID
    """

    deleted = delete_resume_by_id(db, resume_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    return {
        "message": "Resume deleted successfully",
        "resume_id": resume_id
    }
