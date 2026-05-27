"""
Celery application instance and configuration for the Edumin backend.

Queues:
  - default     : general-purpose tasks
  - curriculum  : file processing and topic extraction
  - evaluation  : AI evaluation tasks
  - adaptation  : LLM simplification tasks

Broker and result backend are configured via settings.CELERY_BROKER_URL
and settings.CELERY_RESULT_BACKEND (both default to Redis).
"""

from celery import Celery

from app.core.config import settings

# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

celery_app = Celery(
    "edumin",
    broker=settings.CELERY_BROKER_URL,
    result_backend=settings.CELERY_RESULT_BACKEND,
)

# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # ---------------------------------------------------------------------------
    # Timezone
    # ---------------------------------------------------------------------------
    timezone="UTC",
    enable_utc=True,
    # ---------------------------------------------------------------------------
    # Task routing — map task name prefixes to dedicated queues
    # ---------------------------------------------------------------------------
    task_routes={
        "app.workers.tasks.process_uploaded_file": {"queue": "curriculum"},
        "app.workers.tasks.run_evaluation": {"queue": "evaluation"},
        "app.workers.tasks.run_simplification": {"queue": "adaptation"},
        # Catch-all for any unrouted tasks
        "app.workers.tasks.*": {"queue": "default"},
    },
    # ---------------------------------------------------------------------------
    # Retry defaults
    # ---------------------------------------------------------------------------
    task_max_retries=3,
    task_default_retry_delay=60,  # seconds
)
