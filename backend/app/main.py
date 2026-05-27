"""
Edumin API — application entry point.

Creates the FastAPI application, registers middleware, mounts the v1 router,
and wires up startup/shutdown lifecycle events.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.observability import setup_observability


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.

    Startup:
      - Initialise OpenTelemetry tracing and Sentry via setup_observability.

    Shutdown:
      - (reserved for graceful cleanup — e.g. closing DB pools, flushing spans)
    """
    # Startup
    setup_observability(app)

    yield

    # Shutdown — nothing to do yet; add cleanup here as needed.


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------


app = FastAPI(
    title="Edumin API",
    version="0.1.0",
    description=(
        "Adaptive learning platform API — curriculum ingestion, "
        "Feynman-technique evaluation, and content simplification."
    ),
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------

app.include_router(api_router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["health"], summary="Service health check")
async def health() -> dict:
    """Return a simple liveness probe response."""
    return {
        "status": "ok",
        "service": "edumin",
        "version": "0.1.0",
    }
