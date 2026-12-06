"""Centralized, typed configuration. Fails fast on invalid values."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = Path(__file__).resolve().parent / "sql"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    cs_env: str = Field(default="dev")
    cs_db_path: str = Field(default="data/edu_cs.db")

    cs_session_token_secret: str = Field(default="dev-session-secret-change-me-32bytes!")
    cs_admin_jwt_secret: str = Field(default="dev-admin-secret-change-me-32bytes!")
    cs_session_token_ttl_hours: int = Field(default=24, ge=1)
    cs_admin_jwt_ttl_hours: int = Field(default=8, ge=1)

    cs_demo_mode: bool = Field(default=True)
    cs_demo_allowed_user_ids: str = Field(default="1001,1002,1003")
    cs_demo_access_code: str = Field(default="DEMO-2026")

    edu_data_mode: str = Field(default="fake")
    edu_data_base_url: str = Field(default="")
    edu_data_service_key: str = Field(default="")
    edu_data_timeout_ms: int = Field(default=3000, ge=100)

    cs_llm_mode: str = Field(default="mock")
    cs_llm_model: str = Field(default="claude-sonnet-5-5")
    cs_llm_base_url: str = Field(default="")
    cs_llm_api_key: str = Field(default="")
    cs_llm_timeout_ms: int = Field(default=15000, ge=100)
    cs_embedding_enabled: bool = Field(default=False)

    cs_rate_limit_messages_per_minute: int = Field(default=30, ge=1)
    cs_rate_limit_sessions_per_minute: int = Field(default=5, ge=1)
    cs_admin_login_max_failures: int = Field(default=5, ge=1)
    cs_admin_login_lock_minutes: int = Field(default=15, ge=1)

    cs_cors_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")

    @field_validator("cs_env")
    @classmethod
    def validate_env(cls, value: str) -> str:
        value = value.lower().strip()
        if value not in {"dev", "test", "staging", "prod"}:
            raise ValueError("CS_ENV must be one of dev/test/staging/prod")
        return value

    @field_validator("edu_data_mode")
    @classmethod
    def validate_edu_mode(cls, value: str) -> str:
        value = value.lower().strip()
        if value not in {"fake", "http"}:
            raise ValueError("EDU_DATA_MODE must be fake or http")
        return value

    @field_validator("cs_llm_mode")
    @classmethod
    def validate_llm_mode(cls, value: str) -> str:
        value = value.lower().strip()
        if value not in {"mock", "anthropic", "openai_compatible"}:
            raise ValueError("CS_LLM_MODE must be mock/anthropic/openai_compatible")
        return value

    @property
    def allowed_user_ids(self) -> set[int]:
        return {int(x.strip()) for x in self.cs_demo_allowed_user_ids.split(",") if x.strip()}

    @property
    def cors_origins(self) -> list[str]:
        return [x.strip() for x in self.cs_cors_origins.split(",") if x.strip()]

    def db_path(self) -> Path:
        path = Path(self.cs_db_path)
        return path if path.is_absolute() else ROOT / path

    def sql_path(self, name: str) -> Path:
        return SQL_DIR / name


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
