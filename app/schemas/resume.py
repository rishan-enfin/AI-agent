# app/schemas/resume.py

from typing import List
from pydantic import BaseModel, ConfigDict


class ResumeBase(BaseModel):
    filename: str
    skills: List[str] = []


class ResumeCreate(BaseModel):
    filename: str


class ResumeResponse(ResumeBase):
    id: int
    message: str

    model_config = ConfigDict(from_attributes=True)


class ResumeDetailResponse(ResumeBase):
    id: int
    raw_text: str
    message: str

    model_config = ConfigDict(from_attributes=True)


class ResumeListItem(BaseModel):
    id: int
    filename: str
    skills: List[str] = []

    model_config = ConfigDict(from_attributes=True)