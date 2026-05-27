"""
Application configuration using pydantic-settings.

Settings are loaded from environment variables and/or a .env file.
All fields are grouped by concern:
  - App metadata
  - Security / JWT
  - Database (PostgreSQL + asyncpg)
  - Redis
  - OpenSearch
  - MinIO (object storage)
  - Celery (task queue)
  - AI / ML models
  - Observability (OpenTelemetry + Sentry)
  - CORS / rate limiting
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Central configuration for the Edumin backend.

    Groups:
    -------
    App metadata:
        APP_NAME, APP_VERSION, DEBUG, ENVIRONMENT

    Security / JWT:
        SECRET_KEY, JWT_ALGORITHM,
        ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS

    Database:
        DATABASE_URL, DATABASE_POOL_SIZE, DATABASE_MAX_OVERFLOW

    Redis:
        REDIS_URL

    OpenSearch:
        OPENSEARCH_URL

    MinIO (object storage):
        MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY,
        MINIO_BUCKET_NAME, MINIO_USE_SSL

    Celery (task queue):
        CELERY_BROKER_URL, CELERY_RESULT_BACKEND

    AI / ML:
        ANTHROPIC_API_KEY, OPENAI_API_KEY,
        EMBEDDING_MODEL, SIMILARITY_THRESHOLD

    Observability:
        OTEL_EXPORTER_OTLP_ENDPOINT, SENTRY_DSN

    API / CORS:
        CORS_ORIGINS, API_RATE_LIMIT_PER_MINUTE
    """

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    # -------------------------------------------------------------------------
    # App metadata
    # -------------------------------------------------------------------------
    APP_NAME: str = "Edumin"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"  # development | staging | production

    # -------------------------------------------------------------------------
    # Security / JWT
    # -------------------------------------------------------------------------
    SECRET_KEY: str  # Required — no default; must be set in environment
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # -------------------------------------------------------------------------
    # Database (PostgreSQL via asyncpg)
    # -------------------------------------------------------------------------
    DATABASE_URL: str  # Required — e.g. postgresql+asyncpg://user:pass@host/db
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # -------------------------------------------------------------------------
    # Redis
    # -------------------------------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"

    # -------------------------------------------------------------------------
    # OpenSearch
    # -------------------------------------------------------------------------
    OPENSEARCH_URL: str = "http://localhost:9200"

    # -------------------------------------------------------------------------
    # MinIO (S3-compatible object storage)
    # -------------------------------------------------------------------------
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "edumin-uploads"
    MINIO_USE_SSL: bool = False

    # -------------------------------------------------------------------------
    # Celery (task queue)
    # -------------------------------------------------------------------------
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # -------------------------------------------------------------------------
    # AI / ML
    # -------------------------------------------------------------------------
    ANTHROPIC_API_KEY: str  # Required — no default; must be set in environment
    OPENAI_API_KEY: str = ""  # Optional fallback
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    SIMILARITY_THRESHOLD: float = Field(default=0.85, ge=0.0, le=1.0)

    # -------------------------------------------------------------------------
    # Observability (OpenTelemetry + Sentry)
    # -------------------------------------------------------------------------
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    SENTRY_DSN: str = ""

    # -------------------------------------------------------------------------
    # API / CORS
    # -------------------------------------------------------------------------
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    API_RATE_LIMIT_PER_MINUTE: int = 60


# Module-level singleton — instantiated once at import time.
settings = Settings()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return the application settings singleton.

    Intended for use as a FastAPI dependency::

        from fastapi import Depends
        from app.core.config import get_settings, Settings

        @router.get("/info")
        def info(cfg: Settings = Depends(get_settings)):
            return {"app": cfg.APP_NAME}

    The result is cached so the Settings object is constructed only once.
    """
    return settings
