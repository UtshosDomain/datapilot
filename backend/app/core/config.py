"""Backend configuration"""
import json
import os
from pathlib import Path
from typing import List, Optional, Union

from pydantic import field_validator
from pydantic_settings import BaseSettings, EnvSettingsSource


# Placeholder JWT secrets we refuse to accept outside development.
_INSECURE_JWT_SECRETS = {
    "",
    "your-secret-key-change-in-production",
    "your_super_secret_jwt_key_change_this_in_production",
}


class _RawStringEnvSource(EnvSettingsSource):
    """Env source that hands CORS_ORIGINS through unparsed.

    Default behaviour JSON-decodes complex fields and hard-crashes boot on
    any non-strict-JSON value (a stray quote in a dashboard is enough). The
    field validator below parses tolerantly instead.
    """

    def prepare_field_value(self, field_name, field, value, value_is_complex):
        if field_name == "CORS_ORIGINS":
            return value
        return super().prepare_field_value(field_name, field, value, value_is_complex)


class Settings(BaseSettings):
    """Application settings"""

    # API
    PROJECT_NAME: str = "DataPilot"
    PROJECT_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str = (
        "postgresql://datapilot:datapilot@localhost:5432/datapilot"
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Security
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 30
    JWT_REFRESH_EXPIRATION_DAYS: int = 7

    # CORS — parsed tolerantly; accepts strict JSON arrays as well as
    # comma-separated values with optional brackets/quotes.
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, v: Union[List[str], str, None]) -> List[str]:
        if v is None:
            return []
        if isinstance(v, (list, tuple)):
            return [str(item).strip() for item in v if str(item).strip()]
        raw = str(v).strip()
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except (json.JSONDecodeError, ValueError):
            pass
        items = []
        for part in raw.strip("[]").split(","):
            cleaned = part.strip().strip("'\"").strip()
            if cleaned:
                items.append(cleaned)
        return items

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        return (
            init_settings,
            _RawStringEnvSource(settings_cls),
            dotenv_settings,
            file_secret_settings,
        )

    # API
    API_V1_PREFIX: str = "/api/v1"

    # File Upload — store under a project-local "uploads" directory by default so
    # the app runs both inside Docker (where /app/uploads is a mounted volume)
    # and on a developer machine without needing absolute paths.
    MAX_FILE_SIZE_MB: int = 500
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    UPLOAD_DIR: str = str(Path(__file__).resolve().parents[3] / "uploads")
    ALLOWED_UPLOAD_FORMATS: list[str] = ["csv", "xlsx", "parquet"]

    # Logging
    LOG_LEVEL: str = "INFO"
    # Force JSON logs on/off; None = auto (JSON outside development).
    LOG_JSON: Optional[bool] = None

    # Rate limiting (Phase 10): fixed-window, in-memory, applied to auth
    # routes. Per-instance state — switch to a shared store when running
    # multiple replicas.
    AUTH_RATE_LIMIT_MAX_REQUESTS: int = 10
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    def model_post_init(self, __context) -> None:  # type: ignore[override]
        # Resolve relative upload dir against CWD when one was provided via env.
        upload = Path(self.UPLOAD_DIR)
        if not upload.is_absolute():
            self.UPLOAD_DIR = str((Path.cwd() / upload).resolve())

        if (
            self.ENVIRONMENT.lower() != "development"
            and self.JWT_SECRET_KEY in _INSECURE_JWT_SECRETS
        ):
            raise RuntimeError(
                "JWT_SECRET_KEY must be set to a strong, non-default value when "
                "ENVIRONMENT is not 'development'."
            )

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
