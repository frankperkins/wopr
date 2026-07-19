from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None  # for follow-up turns, if you add threads later


class ChatResponse(BaseModel):
    conversation_id: str
    run_id: str
    answer: str
    status: str
    duration_ms: float
    tool_called: Optional[str] = None


class ConversationOut(BaseModel):
    id: str
    timestamp: datetime
    question: str
    answer: Optional[str]
    duration_ms: Optional[float]
    status: str
    api_used: Optional[str]
    success: Optional[bool]

    class Config:
        from_attributes = True


class AgentStepOut(BaseModel):
    id: str
    name: str
    status: str
    started: datetime
    completed: Optional[datetime]
    step_metadata: Optional[str]

    class Config:
        from_attributes = True


class ToolInvocationOut(BaseModel):
    id: str
    tool_name: str
    request_json: Optional[str]
    response_json: Optional[str]
    execution_time_ms: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


class ErrorLogOut(BaseModel):
    id: str
    exception: str
    stacktrace: Optional[str]
    retry_attempt: int
    created_at: datetime

    class Config:
        from_attributes = True


class AgentRunOut(BaseModel):
    id: str
    conversation_id: str
    started: datetime
    completed: Optional[datetime]
    final_status: str
    steps: list[AgentStepOut] = []
    tool_invocations: list[ToolInvocationOut] = []
    errors: list[ErrorLogOut] = []

    class Config:
        from_attributes = True


class AuditDetail(BaseModel):
    conversation: ConversationOut
    runs: list[AgentRunOut]


class MetricsOut(BaseModel):
    average_latency_ms: float
    success_rate: float
    failure_rate: float
    total_requests: int


class ComponentStatus(BaseModel):
    name: str
    status: str  # "up" | "down" | "degraded" | "not_configured"
    detail: Optional[str] = None


class StatusOut(BaseModel):
    llm: ComponentStatus
    mcp: ComponentStatus
    weather_api: ComponentStatus
    database: ComponentStatus
    version: str
