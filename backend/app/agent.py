"""
The agent execution pipeline (spec section 9):

  Question Received -> Guardrail Check -> Intent Detection -> LLM Decision
  -> Tool Selection -> MCP Request -> Weather API -> JSON Returned
  -> LLM Response -> Save Conversation -> Return Response

Every stage is persisted as an AgentStep so the Audit page (section 11) can
render a full timeline, and every tool call is persisted as a
ToolInvocation with request/response payloads and timing.
"""
from __future__ import annotations

import json
import logging
import time
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.guardrails import REJECTION_MESSAGE, run_guardrails
from app.llm_client import LLMClient
from app.mcp_client import call_weather_lookup
from app.models import AgentRun, AgentStep, Conversation, ErrorLog, ToolInvocation

logger = logging.getLogger("wopr.agent")

MAX_TOOL_RETRIES = 2

# Substrings of provider error messages that indicate the request itself is
# invalid (bad location, bad params) rather than a transient failure —
# retrying these will never succeed, so we fail fast instead of burning
# MAX_TOOL_RETRIES attempts on something that can't change.
NON_RETRYABLE_ERROR_MARKERS = (
    "not found",
    "invalid location",
    "unknown location",
    "bad request",
)


def _is_retryable_error(error_message: str) -> bool:
    lowered = error_message.lower()
    return not any(marker in lowered for marker in NON_RETRYABLE_ERROR_MARKERS)


@dataclass
class AgentResult:
    conversation_id: str
    run_id: str
    answer: str
    status: str  # completed | failed | rejected
    duration_ms: float
    tool_called: str | None


class StepRecorder:
    """Helper to create+update AgentStep rows and emit structured logs."""

    def __init__(self, db: Session, run: AgentRun):
        self.db = db
        self.run = run

    def step(self, name: str):
        return _StepContext(self.db, self.run, name)


class _StepContext:
    def __init__(self, db: Session, run: AgentRun, name: str):
        self.db = db
        self.run = run
        self.name = name
        self.record: AgentStep | None = None

    def __enter__(self) -> "_StepContext":
        self.record = AgentStep(run_id=self.run.id, name=self.name, status="running")
        self.db.add(self.record)
        self.db.flush()
        logger.info("step_started", extra={"run_id": self.run.id, "step": self.name})
        return self

    def set_metadata(self, metadata: dict) -> None:
        if self.record:
            self.record.step_metadata = json.dumps(metadata)

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        assert self.record is not None
        self.record.completed = datetime.now(timezone.utc)
        if exc_type is not None:
            self.record.status = "failed"
            logger.error(
                "step_failed",
                extra={"run_id": self.run.id, "step": self.name},
                exc_info=(exc_type, exc_val, exc_tb),
            )
        else:
            self.record.status = "completed"
            logger.info("step_completed", extra={"run_id": self.run.id, "step": self.name})
        self.db.flush()
        return False  # never suppress exceptions


async def run_agent(db: Session, message: str, llm_client: LLMClient | None = None) -> AgentResult:
    llm_client = llm_client or LLMClient()
    start = time.perf_counter()

    conversation = Conversation(question=message, status="running")
    db.add(conversation)
    db.flush()

    run = AgentRun(conversation_id=conversation.id, final_status="running")
    db.add(run)
    db.flush()

    recorder = StepRecorder(db, run)
    tool_called: str | None = None

    try:
        # --- Guardrail check ---
        with recorder.step("guardrail_check") as step:
            guardrail_result = await run_guardrails(message, llm_client)
            step.set_metadata({"allowed": guardrail_result.allowed, "reason": guardrail_result.reason})

        if not guardrail_result.allowed:
            conversation.answer = REJECTION_MESSAGE
            conversation.status = "rejected"
            conversation.success = False
            run.final_status = "rejected"
            run.completed = datetime.now(timezone.utc)
            db.flush()
            duration_ms = (time.perf_counter() - start) * 1000
            conversation.duration_ms = duration_ms
            db.commit()
            return AgentResult(
                conversation_id=conversation.id,
                run_id=run.id,
                answer=REJECTION_MESSAGE,
                status="rejected",
                duration_ms=duration_ms,
                tool_called=None,
            )

        # --- Intent detection / LLM decision ---
        with recorder.step("intent_detection") as step:
            intent = await llm_client.extract_intent(message)
            step.set_metadata(intent)

        weather_json = None
        if intent.get("needs_weather_data") and intent.get("location"):
            location = intent["location"]
            date = intent.get("date")
            forecast_type = intent.get("forecast_type", "daily")
            tool_called = "weather_lookup"

            with recorder.step("tool_selection") as step:
                step.set_metadata({"tool": "weather_lookup", "location": location})

            weather_json = await _call_tool_with_retry(
                db, run, location, date, forecast_type
            )

        # --- LLM response generation ---
        with recorder.step("llm_response") as step:
            answer = await llm_client.generate_response(message, weather_json)
            step.set_metadata({"had_weather_data": weather_json is not None})

        duration_ms = (time.perf_counter() - start) * 1000

        conversation.answer = answer
        conversation.status = "completed"
        conversation.success = True
        conversation.duration_ms = duration_ms
        conversation.api_used = "xweather" if weather_json else None
        run.final_status = "completed"
        run.completed = datetime.now(timezone.utc)
        db.commit()

        return AgentResult(
            conversation_id=conversation.id,
            run_id=run.id,
            answer=answer,
            status="completed",
            duration_ms=duration_ms,
            tool_called=tool_called,
        )

    except Exception as exc:
        db.add(
            ErrorLog(
                run_id=run.id,
                exception=str(exc),
                stacktrace=traceback.format_exc(),
            )
        )
        fallback_answer = (
            "I couldn't retrieve current weather information because all configured "
            "weather providers are currently unavailable. Please try again in a few minutes."
        )
        conversation.answer = fallback_answer
        conversation.status = "failed"
        conversation.success = False
        duration_ms = (time.perf_counter() - start) * 1000
        conversation.duration_ms = duration_ms
        run.final_status = "failed"
        run.completed = datetime.now(timezone.utc)
        db.commit()
        logger.error("agent_run_failed", extra={"run_id": run.id}, exc_info=True)

        return AgentResult(
            conversation_id=conversation.id,
            run_id=run.id,
            answer=fallback_answer,
            status="failed",
            duration_ms=duration_ms,
            tool_called=tool_called,
        )


async def _call_tool_with_retry(
    db: Session, run: AgentRun, location: str, date: str | None, forecast_type: str
) -> dict:
    """
    Calls the MCP weather tool, retrying up to MAX_TOOL_RETRIES times on
    failure before giving up (spec section 15: Weather API unavailable ->
    Retry -> Fallback API -> Graceful message). With only one provider
    configured (xweather), "fallback API" degrades to "graceful failure
    message", which the caller (run_agent) handles.
    """
    last_error: Exception | None = None
    for attempt in range(MAX_TOOL_RETRIES + 1):
        request_payload = {"location": location, "date": date, "forecast_type": forecast_type}
        started = time.perf_counter()
        try:
            with_step_name = "mcp_request" if attempt == 0 else f"mcp_request_retry_{attempt}"
            with StepRecorder(db, run).step(with_step_name) as step:
                result = await call_weather_lookup(location=location, date=date, forecast_type=forecast_type)
                elapsed_ms = (time.perf_counter() - started) * 1000
                step.set_metadata({"attempt": attempt, "elapsed_ms": elapsed_ms})

            db.add(
                ToolInvocation(
                    run_id=run.id,
                    tool_name="weather_lookup",
                    request_json=json.dumps(request_payload),
                    response_json=json.dumps(result),
                    execution_time_ms=elapsed_ms,
                )
            )
            db.flush()

            if result.get("success"):
                return result["data"]

            error_message = result.get("error", "unknown weather provider error")
            last_error = RuntimeError(error_message)
            db.add(
                ErrorLog(
                    run_id=run.id,
                    exception=str(last_error),
                    retry_attempt=attempt,
                )
            )
            db.flush()

            if not _is_retryable_error(error_message):
                logger.info(
                    "non_retryable_error_stopping_early",
                    extra={"run_id": run.id, "step": with_step_name},
                )
                break

        except Exception as exc:  # transport-level failure (MCP process, network, etc.)
            last_error = exc
            db.add(ErrorLog(run_id=run.id, exception=str(exc), retry_attempt=attempt))
            db.flush()

    assert last_error is not None
    raise last_error