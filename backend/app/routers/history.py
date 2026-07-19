from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation
from app.schemas import ConversationOut

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=list[ConversationOut])
def list_history(
    db: Session = Depends(get_db),
    q: Optional[str] = Query(None, description="Free-text search over question/answer"),
    success: Optional[bool] = Query(None, description="Filter by success/failure"),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
) -> list[Conversation]:
    stmt = select(Conversation).order_by(Conversation.timestamp.desc())

    if q:
        like = f"%{q}%"
        stmt = stmt.where((Conversation.question.ilike(like)) | (Conversation.answer.ilike(like)))
    if success is not None:
        stmt = stmt.where(Conversation.success == success)
    if date_from:
        stmt = stmt.where(Conversation.timestamp >= date_from)
    if date_to:
        stmt = stmt.where(Conversation.timestamp <= date_to)

    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation
