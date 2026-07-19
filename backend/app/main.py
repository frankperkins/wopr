from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.logging_config import configure_logging
from app.routers import audit, chat, history, status

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("wopr.main")

app = FastAPI(
    title="WOPR - Weather Operation Plan Response",
    description="Local AI-powered weather assistant with MCP tool calling and full audit trail.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(audit.router)
app.include_router(status.router)


@app.on_event("startup")
def on_startup() -> None:
    logger.info(f"WOPR starting in {settings.app_env} mode")
    init_db()
    if not settings.weather_credentials_configured():
        logger.warning(
            "xweather credentials not configured — weather lookups will fail until "
            "XWEATHER_CLIENT_ID and XWEATHER_CLIENT_SECRET are set in .env"
        )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
