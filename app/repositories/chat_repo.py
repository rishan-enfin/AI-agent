import uuid
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.chat_session import ChatSession, ChatMessage


def create_session(db: Session, title: Optional[str] = None) -> ChatSession:
    session_id = uuid.uuid4().hex[:16]
    chat_session = ChatSession(session_id=session_id, title=title)
    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)
    return chat_session


def get_session(db: Session, session_id: str) -> Optional[ChatSession]:
    return (
        db.query(ChatSession)
        .filter(ChatSession.session_id == session_id)
        .first()
    )


def list_sessions(db: Session, limit: int = 50) -> List[ChatSession]:
    return (
        db.query(ChatSession)
        .order_by(ChatSession.updated_at.desc())
        .limit(limit)
        .all()
    )


def delete_session(db: Session, session_id: str) -> bool:
    session = get_session(db, session_id)
    if not session:
        return False
    db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).delete()
    db.delete(session)
    db.commit()
    return True


def add_message(
    db: Session,
    session_id: str,
    role: str,
    content: Optional[str] = None,
    tool_calls: Optional[list] = None,
    tool_call_id: Optional[str] = None,
    name: Optional[str] = None,
) -> ChatMessage:
    msg = ChatMessage(
        session_id=session_id,
        role=role,
        content=content,
        tool_calls=tool_calls,
        tool_call_id=tool_call_id,
        name=name,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def get_messages(
    db: Session, session_id: str, limit: int = 100
) -> List[ChatMessage]:
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.id.asc())
        .limit(limit)
        .all()
    )
