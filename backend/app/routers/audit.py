from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import AgentRun, Conversation
from app.schemas import AuditDetail, MetricsOut

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/{conversation_id}", response_model=AuditDetail)
def get_audit_detail(conversation_id: str, db: Session = Depends(get_db)) -> AuditDetail:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    stmt = (
        select(AgentRun)
        .where(AgentRun.conversation_id == conversation_id)
        .options(
            selectinload(AgentRun.steps),
            selectinload(AgentRun.tool_invocations),
            selectinload(AgentRun.errors),
        )
        .order_by(AgentRun.started.asc())
    )
    runs = list(db.scalars(stmt).all())
    return AuditDetail(conversation=conversation, runs=runs)


@router.get("/metrics/summary", response_model=MetricsOut)
def get_metrics(db: Session = Depends(get_db)) -> MetricsOut:
    total = db.scalar(select(func.count()).select_from(Conversation)) or 0
    if total == 0:
        return MetricsOut(average_latency_ms=0, success_rate=0, failure_rate=0, total_requests=0)

    avg_latency = db.scalar(select(func.avg(Conversation.duration_ms))) or 0.0
    succeeded = (
        db.scalar(select(func.count()).select_from(Conversation).where(Conversation.success.is_(True))) or 0
    )
    failed = (
        db.scalar(select(func.count()).select_from(Conversation).where(Conversation.success.is_(False))) or 0
    )

    return MetricsOut(
        average_latency_ms=round(avg_latency, 2),
        success_rate=round(succeeded / total, 4),
        failure_rate=round(failed / total, 4),
        total_requests=total,
    )
