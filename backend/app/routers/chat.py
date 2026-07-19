from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agent import run_agent
from app.database import get_db
from app.schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    result = await run_agent(db, payload.message)
    return ChatResponse(
        conversation_id=result.conversation_id,
        run_id=result.run_id,
        answer=result.answer,
        status=result.status,
        duration_ms=result.duration_ms,
        tool_called=result.tool_called,
    )
