# app/api/deps.py

from typing import Generator
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings


def get_database() -> Generator[Session, None, None]:
    """
    Wrapper dependency for database session.
    Usage:
        db: Session = Depends(get_database)
    """
    yield from get_db()


def get_app_settings():
    """
    Dependency to access application settings.
    Usage:
        config = Depends(get_app_settings)
    """
    return settings
