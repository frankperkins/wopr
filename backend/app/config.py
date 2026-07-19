"""
Central configuration for WOPR.

Secrets (API keys/credentials) are NEVER hardcoded and are NEVER logged.
They are loaded from environment variables / a local .env file (which is
gitignored) via pydantic-settings. In production, the same env vars should
be injected by your process manager / container orchestrator / secrets
manager (Docker secrets, Vault, AWS Secrets Manager, etc.) instead of a
.env file on disk.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App ---
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    # --- Database ---
    database_url: str = Field(default="sqlite:///./wopr.db", alias="DATABASE_URL")

    # --- xweather (Aeris) credentials ---
    # xweather's API uses a client_id/client_secret pair rather than a single
    # bearer key. Both are treated as secrets.
    xweather_client_id: str = Field(default="", alias="XWEATHER_CLIENT_ID")
    xweather_client_secret: str = Field(default="", alias="XWEATHER_CLIENT_SECRET")
    xweather_base_url: str = Field(
        default="https://data.api.xweather.com", alias="XWEATHER_BASE_URL"
    )

    # --- Local LLM ---
    ollama_host: str = Field(default="http://localhost:11434", alias="OLLAMA_HOST")
    ollama_model: str = Field(default="llama3", alias="OLLAMA_MODEL")

    @field_validator("xweather_client_id", "xweather_client_secret")
    @classmethod
    def _warn_if_missing(cls, v: str) -> str:
        # Intentionally not raising here so the app can still boot (e.g. for
        # unit tests that mock the provider) — the weather adapter itself
        # raises a clear error at call-time if credentials are absent.
        return v

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def weather_credentials_configured(self) -> bool:
        return bool(self.xweather_client_id and self.xweather_client_secret)

    def __repr__(self) -> str:  # never leak secrets in logs/repr
        return (
            f"Settings(app_env={self.app_env!r}, database_url={self.database_url!r}, "
            f"xweather_base_url={self.xweather_base_url!r}, "
            f"xweather_configured={self.weather_credentials_configured()}, "
            f"ollama_host={self.ollama_host!r}, ollama_model={self.ollama_model!r})"
        )

    __str__ = __repr__


@lru_cache
def get_settings() -> Settings:
    return Settings()
