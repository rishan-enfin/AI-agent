from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class AgentRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class PendingAction(BaseModel):
    type: str
    action: Optional[str] = None
    reason: Optional[str] = None
    impact: Optional[str] = None
    question: Optional[str] = None
    options: Optional[List[str]] = None


class AgentResponse(BaseModel):
    session_id: str
    reply: str
    tools_used: List[str] = []
    reflection: Optional[Dict[str, Any]] = None
    pending_action: Optional[PendingAction] = None


class SessionListItem(BaseModel):
    session_id: str
    title: Optional[str] = None
    created_at: str
    updated_at: str


class SessionHistoryMessage(BaseModel):
    role: str
    content: Optional[str] = None
    created_at: str


class InsightResponse(BaseModel):
    id: int
    insight_type: str
    title: str
    content: str
    score: Optional[float] = None
    resume_id: Optional[int] = None
    job_id: Optional[int] = None
    is_read: bool
    created_at: str


class MemoryResponse(BaseModel):
    id: int
    category: str
    content: str
    relevance_score: float
