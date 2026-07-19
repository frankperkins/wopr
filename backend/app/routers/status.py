from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.llm_client import LLMClient
from app.mcp_client import call_weather_lookup
from app.schemas import ComponentStatus, StatusOut

router = APIRouter(prefix="/api/status", tags=["status"])

APP_VERSION = "0.1.0"


@router.get("", response_model=StatusOut)
async def get_status(db: Session = Depends(get_db)) -> StatusOut:
    settings = get_settings()

    # Database
    try:
        db.execute(text("SELECT 1"))
        database_status = ComponentStatus(name="database", status="up")
    except Exception as exc:
        database_status = ComponentStatus(name="database", status="down", detail=str(exc))

    # LLM
    try:
        llm_ok = await LLMClient(settings).health_check()
        llm_status = ComponentStatus(
            name="llm", status="up" if llm_ok else "down", detail=settings.ollama_model
        )
    except Exception as exc:
        llm_status = ComponentStatus(name="llm", status="down", detail=str(exc))

    # Weather API (xweather) — a lightweight check that credentials exist;
    # a full live call is only made for real chat requests to avoid burning
    # API quota on every status page load.
    if not settings.weather_credentials_configured():
        weather_status = ComponentStatus(
            name="weather_api", status="not_configured", detail="xweather credentials missing"
        )
    else:
        weather_status = ComponentStatus(name="weather_api", status="up", detail="xweather (credentials present)")

    # MCP — a real check spawns the MCP server subprocess and does a tiny call.
    try:
        result = await call_weather_lookup(location="Barcelona", forecast_type="conditions")
        mcp_status = ComponentStatus(
            name="mcp", status="up" if result.get("success") else "degraded", detail=result.get("error")
        )
    except Exception as exc:
        mcp_status = ComponentStatus(name="mcp", status="down", detail=str(exc))

    return StatusOut(
        llm=llm_status,
        mcp=mcp_status,
        weather_api=weather_status,
        database=database_status,
        version=APP_VERSION,
    )
