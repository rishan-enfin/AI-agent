# app/schemas/matcher.py

from typing import List, Optional
from pydantic import BaseModel, Field


class MatchRequest(BaseModel):
    resume_id: int = Field(..., gt=0)
    job_id: int = Field(..., gt=0)


class MatchResponse(BaseModel):
    resume_id: int
    job_id: int

    match_score: float
    semantic_score: float

    matched_skills: List[str] = []
    missing_skills: List[str] = []

    summary: str


class RankRequest(BaseModel):
    job_id: int = Field(..., gt=0)
    resume_ids: List[int] = Field(..., min_length=1)


class RankedCandidate(BaseModel):
    resume_id: int
    filename: str
    score: float
    skill_score: Optional[float] = None
    experience_score: Optional[float] = None
    location_score: Optional[float] = None


class RankResponse(BaseModel):
    job_id: int
    job_title: str
    count: int
    ranked_candidates: List[RankedCandidate]