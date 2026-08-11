"""Backend configuration"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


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

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost"]

    # API
    API_V1_PREFIX: str = "/api/v1"

    # File Upload
    MAX_FILE_SIZE_MB: int = 500
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    UPLOAD_DIR: str = "/app/uploads"
    ALLOWED_UPLOAD_FORMATS: list[str] = ["csv", "xlsx", "parquet"]

    # Logging
    LOG_LEVEL: str = "INFO"

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
