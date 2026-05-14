# app/models/resume.py

from sqlalchemy import Column, Integer, String, Text, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.core.database import Base


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)
    email = Column(String(255), nullable=True)

    # Store extracted skills as JSON array
    # Example: ["Python", "FastAPI", "AWS"]
    skills = Column(JSON, nullable=False, default=list)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint('email', name='uq_resume_email', deferrable=True, initially='DEFERRED'),
    )

    def __repr__(self):
        return f"<Resume id={self.id} filename={self.filename} email={self.email}>"