# app/schemas/job.py

from typing import List
from pydantic import BaseModel, ConfigDict


class JobBase(BaseModel):
    title: str
    description: str
    skills: List[str] = []


class JobCreate(BaseModel):
    title: str
    description: str


class JobUpdate(BaseModel):
    title: str | None = None
    description: str | None = None


class JobResponse(JobBase):
    id: int
    message: str

    model_config = ConfigDict(from_attributes=True)


class JobDetailResponse(JobBase):
    id: int
    message: str

    model_config = ConfigDict(from_attributes=True)


class JobListItem(BaseModel):
    id: int
    title: str
    skills: List[str] = []

    model_config = ConfigDict(from_attributes=True)