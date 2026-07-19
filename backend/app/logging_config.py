"""
Structured JSON logging so every stage of the agent pipeline produces
machine-parseable log lines (section 9 / 14 of the project spec).
"""
from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime, timezone

_SECRET_PATTERNS = [
    re.compile(r"(client_secret\"?\s*[:=]\s*\"?)([^\",\s]+)", re.IGNORECASE),
    re.compile(r"(client_id\"?\s*[:=]\s*\"?)([^\",\s]+)", re.IGNORECASE),
    re.compile(r"(api_key\"?\s*[:=]\s*\"?)([^\",\s]+)", re.IGNORECASE),
]


def _redact(message: str) -> str:
    redacted = message
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(r"\1***REDACTED***", redacted)
    return redacted


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
        }
        for key in ("run_id", "conversation_id", "step", "tool_name"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(level: str = "INFO") -> None:
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.handlers = [handler]
