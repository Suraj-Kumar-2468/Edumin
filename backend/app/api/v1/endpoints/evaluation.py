"""
Evaluation session endpoints.

Routes:
  POST /evaluation/sessions/                          — Open a new evaluation session
  POST /evaluation/sessions/{session_id}/evaluate     — Submit a Feynman response for scoring
  GET  /evaluation/sessions/{session_id}/results      — Retrieve evaluation results
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResultResponse,
    SessionCreate,
    SessionRead,
)
from app.services.evaluation_service import (
    EvaluationService,
    SessionAlreadyCompletedError,
    SessionNotFoundError,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /sessions/
# ---------------------------------------------------------------------------


@router.post(
    "/sessions/",
    response_model=SessionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Open a new evaluation session",
)
async def create_session(
    body: SessionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SessionRead:
    """Create a new evaluation session for a student on a topic."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = EvaluationService(db)
    try:
        session = await service.create_session(body, tenant_id)
    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return SessionRead.model_validate(session)


# ---------------------------------------------------------------------------
# POST /sessions/{session_id}/evaluate
# ---------------------------------------------------------------------------


@router.post(
    "/sessions/{session_id}/evaluate",
    response_model=EvaluationResultResponse,
    summary="Submit a Feynman response and trigger evaluation scoring",
)
async def submit_evaluation(
    session_id: uuid.UUID,
    body: EvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> EvaluationResultResponse:
    """
    Persist the Feynman response and interaction signals, then queue AI scoring.

    Returns a stub result immediately; the full scores are populated
    asynchronously by the evaluation Celery worker.
    """
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = EvaluationService(db)
    try:
        result = await service.submit_evaluation(session_id, body, tenant_id)
    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    except SessionAlreadyCompletedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    return result


# ---------------------------------------------------------------------------
# GET /sessions/{session_id}/results
# ---------------------------------------------------------------------------


@router.get(
    "/sessions/{session_id}/results",
    response_model=EvaluationResultResponse,
    summary="Retrieve the evaluation results for a session",
)
async def get_results(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> EvaluationResultResponse:
    """Return the current evaluation results (scores and friction events) for a session."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = EvaluationService(db)
    try:
        result = await service.get_results(session_id, tenant_id)
    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return result
