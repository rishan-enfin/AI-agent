import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_database
from app.schemas.agent import (
    AgentRequest,
    AgentResponse,
    SessionListItem,
    SessionHistoryMessage,
    InsightResponse,
    MemoryResponse,
)
from app.services.agent_service import run_agent, run_agent_stream

logger = logging.getLogger(__name__)
from app.repositories.chat_repo import (
    list_sessions,
    get_session,
    get_messages,
    delete_session,
)
from app.repositories.memory_repo import (
    get_all_insights,
    get_unread_insights,
    mark_insight_read,
    get_all_memories,
    delete_memory,
)

router = APIRouter()


@router.get("/health", summary="Agent health check")
def agent_health():
    return {"service": "agent", "status": "healthy"}


@router.post(
    "/",
    response_model=AgentResponse,
    status_code=status.HTTP_200_OK,
    summary="Send a message to the AI agent",
)
def query_agent(
    payload: AgentRequest,
    db: Session = Depends(get_database),
):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    result = run_agent(
        db=db,
        user_message=payload.message.strip(),
        session_id=payload.session_id,
    )
    return result


@router.post("/stream", summary="Stream agent response via SSE")
def query_agent_stream(
    payload: AgentRequest,
    db: Session = Depends(get_database),
):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    def event_generator():
        try:
            for event in run_agent_stream(
                db=db,
                user_message=payload.message.strip(),
                session_id=payload.session_id,
            ):
                event_type = event["event"]
                event_data = json.dumps(event["data"])
                yield f"event: {event_type}\ndata: {event_data}\n\n"
        except Exception as exc:
            logger.exception("Stream error: %s", exc)
            yield f"event: error\ndata: {json.dumps({'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/sessions", response_model=List[SessionListItem], summary="List chat sessions")
def get_sessions(db: Session = Depends(get_database)):
    sessions = list_sessions(db, limit=50)
    return [
        SessionListItem(
            session_id=s.session_id, title=s.title,
            created_at=str(s.created_at), updated_at=str(s.updated_at),
        )
        for s in sessions
    ]


@router.get("/sessions/{session_id}", response_model=List[SessionHistoryMessage])
def get_session_history(session_id: str, db: Session = Depends(get_database)):
    session = get_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    messages = get_messages(db, session_id, limit=200)
    return [
        SessionHistoryMessage(role=m.role, content=m.content, created_at=str(m.created_at))
        for m in messages
        if m.role in ("user", "assistant") and m.content
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_session(session_id: str, db: Session = Depends(get_database)):
    if not delete_session(db, session_id):
        raise HTTPException(status_code=404, detail="Session not found")


@router.get("/insights", response_model=List[InsightResponse], summary="Get proactive insights")
def get_insights(unread_only: bool = False, db: Session = Depends(get_database)):
    items = get_unread_insights(db, limit=30) if unread_only else get_all_insights(db, limit=50)
    return [
        InsightResponse(
            id=i.id, insight_type=i.insight_type, title=i.title, content=i.content,
            score=i.score, resume_id=i.resume_id, job_id=i.job_id,
            is_read=i.is_read, created_at=str(i.created_at),
        )
        for i in items
    ]


@router.post("/insights/{insight_id}/read", summary="Mark insight as read")
def read_insight(insight_id: int, db: Session = Depends(get_database)):
    if not mark_insight_read(db, insight_id):
        raise HTTPException(status_code=404, detail="Insight not found")
    return {"status": "ok"}


@router.get("/memories", response_model=List[MemoryResponse], summary="Get agent memories")
def get_memories(db: Session = Depends(get_database)):
    memories = get_all_memories(db, limit=50)
    return [
        MemoryResponse(id=m.id, category=m.category, content=m.content, relevance_score=m.relevance_score)
        for m in memories
    ]


@router.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_memory(memory_id: int, db: Session = Depends(get_database)):
    if not delete_memory(db, memory_id):
        raise HTTPException(status_code=404, detail="Memory not found")
