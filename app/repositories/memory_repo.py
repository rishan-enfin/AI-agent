from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.models.agent_memory import AgentMemory, ProactiveInsight


def save_memory(
    db: Session, category: str, content: str, relevance_score: float = 1.0
) -> AgentMemory:
    existing = (
        db.query(AgentMemory)
        .filter(AgentMemory.content == content)
        .first()
    )
    if existing:
        existing.relevance_score = max(existing.relevance_score, relevance_score)
        existing.last_accessed = func.now()
        db.commit()
        db.refresh(existing)
        return existing

    memory = AgentMemory(
        category=category,
        content=content,
        relevance_score=relevance_score,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory


def recall_memories(
    db: Session,
    category: Optional[str] = None,
    limit: int = 20,
) -> List[AgentMemory]:
    query = db.query(AgentMemory)
    if category:
        query = query.filter(AgentMemory.category == category)
    memories = (
        query.order_by(AgentMemory.relevance_score.desc())
        .limit(limit)
        .all()
    )
    for m in memories:
        m.last_accessed = func.now()
    db.commit()
    return memories


def get_all_memories(db: Session, limit: int = 50) -> List[AgentMemory]:
    return (
        db.query(AgentMemory)
        .order_by(AgentMemory.last_accessed.desc())
        .limit(limit)
        .all()
    )


def delete_memory(db: Session, memory_id: int) -> bool:
    memory = db.query(AgentMemory).filter(AgentMemory.id == memory_id).first()
    if not memory:
        return False
    db.delete(memory)
    db.commit()
    return True


def create_insight(
    db: Session,
    insight_type: str,
    title: str,
    content: str,
    resume_id: Optional[int] = None,
    job_id: Optional[int] = None,
    score: Optional[float] = None,
) -> ProactiveInsight:
    insight = ProactiveInsight(
        insight_type=insight_type,
        resume_id=resume_id,
        job_id=job_id,
        title=title,
        content=content,
        score=score,
    )
    db.add(insight)
    db.commit()
    db.refresh(insight)
    return insight


def get_unread_insights(db: Session, limit: int = 20) -> List[ProactiveInsight]:
    return (
        db.query(ProactiveInsight)
        .filter(ProactiveInsight.is_read == False)  # noqa: E712
        .order_by(ProactiveInsight.created_at.desc())
        .limit(limit)
        .all()
    )


def get_all_insights(db: Session, limit: int = 50) -> List[ProactiveInsight]:
    return (
        db.query(ProactiveInsight)
        .order_by(ProactiveInsight.created_at.desc())
        .limit(limit)
        .all()
    )


def mark_insight_read(db: Session, insight_id: int) -> bool:
    insight = (
        db.query(ProactiveInsight)
        .filter(ProactiveInsight.id == insight_id)
        .first()
    )
    if not insight:
        return False
    insight.is_read = True
    db.commit()
    return True
