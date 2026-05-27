"""
Content adaptation endpoints.

Routes:
  POST /adaptation/simplify                          — Trigger simplification for a topic
  GET  /adaptation/versions/{topic_id}               — List all simplification versions for a topic
  POST /adaptation/versions/{version_id}/approve     — Approve a pending version
  POST /adaptation/versions/{version_id}/reject      — Reject a pending version
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.schemas.adaptation import (
    ApprovalRequest,
    SimplificationListResponse,
    SimplificationVersionRead,
    SimplifyRequest,
)
from app.services.adaptation_service import (
    AdaptationService,
    VersionAlreadyProcessedError,
    VersionNotFoundError,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /simplify
# ---------------------------------------------------------------------------


@router.post(
    "/simplify",
    response_model=SimplificationVersionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Trigger the simplification pipeline for a topic",
)
async def simplify(
    body: SimplifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SimplificationVersionRead:
    """
    Initiate content simplification for the specified topic.

    Returns the stage-1 ``SimplificationVersion`` record.  Actual LLM
    generation is handled asynchronously by a Celery worker.
    """
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = AdaptationService(db)
    try:
        version = await service.trigger_simplification(body, tenant_id)
    except VersionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return SimplificationVersionRead.model_validate(version)


# ---------------------------------------------------------------------------
# GET /versions/{topic_id}
# ---------------------------------------------------------------------------


@router.get(
    "/versions/{topic_id}",
    response_model=SimplificationListResponse,
    summary="List all simplification versions for a topic",
)
async def list_versions(
    topic_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SimplificationListResponse:
    """Return all simplification versions for the given topic, scoped to the tenant."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = AdaptationService(db)
    try:
        result = await service.list_versions(topic_id, tenant_id)
    except VersionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return result


# ---------------------------------------------------------------------------
# POST /versions/{version_id}/approve
# ---------------------------------------------------------------------------


@router.post(
    "/versions/{version_id}/approve",
    response_model=SimplificationVersionRead,
    summary="Approve a pending simplification version",
)
async def approve_version(
    version_id: uuid.UUID,
    body: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SimplificationVersionRead:
    """Mark the specified simplification version as approved."""
    approver_id = uuid.UUID(current_user["sub"])
    service = AdaptationService(db)
    try:
        version = await service.approve_version(version_id, approver_id, body)
    except VersionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    except VersionAlreadyProcessedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    return SimplificationVersionRead.model_validate(version)


# ---------------------------------------------------------------------------
# POST /versions/{version_id}/reject
# ---------------------------------------------------------------------------


@router.post(
    "/versions/{version_id}/reject",
    response_model=SimplificationVersionRead,
    summary="Reject a pending simplification version",
)
async def reject_version(
    version_id: uuid.UUID,
    body: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SimplificationVersionRead:
    """Mark the specified simplification version as rejected."""
    approver_id = uuid.UUID(current_user["sub"])
    service = AdaptationService(db)
    try:
        version = await service.reject_version(version_id, approver_id, body)
    except VersionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    except VersionAlreadyProcessedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    return SimplificationVersionRead.model_validate(version)
