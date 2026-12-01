"""Environment-driven application configuration."""

from __future__ import annotations

import secrets
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_DEFAULT_DEV_KEY = secrets.token_hex(32)


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "JAN-DRISHTI AI"
    APP_ENV: str = "development"
    DEMO_MODE: bool = True
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = _DEFAULT_DEV_KEY
    CITIZEN_HASH_SALT: str = "demo-local-non-reversible-salt-change-in-prod"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    CSRF_ENABLED: bool = True

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080"
    RATE_LIMIT_PER_MINUTE: int = 180
    LOGIN_RATE_LIMIT_PER_MINUTE: int = 25

    DATABASE_URL: str = "sqlite:///./jan_drishti_demo.db"
    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024
    AI_PROVIDER: str = "deterministic_demo"
    AI_MODEL_VERSION: str = "jan-drishti-nlp-v1.2.0-demo"

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str, info) -> str:
        env = (info.data.get("APP_ENV") or "development").lower()
        if env == "production" and (
            not value or value.startswith("CHANGE_ME") or len(value) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be a >=32-character secret in production."
            )
        return value

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
