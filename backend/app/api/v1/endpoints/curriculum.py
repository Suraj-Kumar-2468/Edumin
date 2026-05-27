"""
Curriculum management endpoints.

Routes:
  GET  /curriculum/syllabi/                        — List all syllabi for the tenant
  POST /curriculum/syllabi/                        — Create a new syllabus
  GET  /curriculum/syllabi/{syllabus_id}           — Retrieve a syllabus
  GET  /curriculum/syllabi/{syllabus_id}/topics    — Get the topic graph for a syllabus
  GET  /curriculum/topics/{topic_id}               — Retrieve a topic with its subtopics
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.schemas.curriculum import (
    SyllabusCreate,
    SyllabusRead,
    TopicDetailRead,
    TopicGraphResponse,
    TopicRead,
)
from app.services.curriculum_service import (
    CurriculumService,
    SyllabusNotFoundError,
    TopicNotFoundError,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# GET /syllabi/
# ---------------------------------------------------------------------------


@router.get(
    "/syllabi/",
    response_model=list[SyllabusRead],
    summary="List all syllabi for the current tenant",
)
async def list_syllabi(
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[SyllabusRead]:
    """Return all non-deleted syllabi belonging to the authenticated tenant."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = CurriculumService(db)
    syllabi = await service.list_syllabi(tenant_id)
    return [SyllabusRead.model_validate(s) for s in syllabi]


# ---------------------------------------------------------------------------
# POST /syllabi/
# ---------------------------------------------------------------------------


@router.post(
    "/syllabi/",
    response_model=SyllabusRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new syllabus",
)
async def create_syllabus(
    body: SyllabusCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SyllabusRead:
    """Create a new syllabus record for the given tenant."""
    service = CurriculumService(db)
    syllabus = await service.create_syllabus(body)
    return SyllabusRead.model_validate(syllabus)


# ---------------------------------------------------------------------------
# GET /syllabi/{syllabus_id}
# ---------------------------------------------------------------------------


@router.get(
    "/syllabi/{syllabus_id}",
    response_model=SyllabusRead,
    summary="Retrieve a syllabus by ID",
)
async def get_syllabus(
    syllabus_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> SyllabusRead:
    """Return the syllabus record for the given ID, scoped to the tenant."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = CurriculumService(db)
    try:
        syllabus = await service.get_syllabus(syllabus_id, tenant_id)
    except SyllabusNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return SyllabusRead.model_validate(syllabus)


# ---------------------------------------------------------------------------
# GET /syllabi/{syllabus_id}/topics
# ---------------------------------------------------------------------------


@router.get(
    "/syllabi/{syllabus_id}/topics",
    response_model=TopicGraphResponse,
    summary="Get the topic dependency graph for a syllabus",
)
async def get_topic_graph(
    syllabus_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TopicGraphResponse:
    """Return all topics and prerequisite edges for the specified syllabus."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = CurriculumService(db)
    try:
        graph = await service.get_topic_graph(syllabus_id, tenant_id)
    except SyllabusNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return graph


# ---------------------------------------------------------------------------
# GET /topics/{topic_id}
# ---------------------------------------------------------------------------


@router.get(
    "/topics/{topic_id}",
    response_model=TopicDetailRead,
    summary="Retrieve a topic with its immediate subtopics",
)
async def get_topic(
    topic_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TopicDetailRead:
    """Return the topic record including its direct children."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = CurriculumService(db)
    try:
        topic = await service.get_topic(topic_id, tenant_id)
    except TopicNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    subtopics = [TopicRead.model_validate(child) for child in topic.children]
    topic_detail = TopicDetailRead.model_validate(topic)
    topic_detail.subtopics = subtopics
    return topic_detail
