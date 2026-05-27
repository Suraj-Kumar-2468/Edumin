"""
Pydantic v2 schemas for curriculum management (syllabi and topics).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict

from app.models.models import SyllabusStatus


# ---------------------------------------------------------------------------
# Syllabus schemas
# ---------------------------------------------------------------------------


class SyllabusCreate(BaseModel):
    """Payload for creating a new syllabus."""

    title: str
    subject: str
    grade_level: str
    tenant_id: uuid.UUID


class SyllabusRead(BaseModel):
    """Public representation of a syllabus."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    title: str
    subject: str
    grade_level: str
    status: SyllabusStatus
    created_at: datetime


# ---------------------------------------------------------------------------
# Topic schemas
# ---------------------------------------------------------------------------


class TopicRead(BaseModel):
    """Public representation of a topic node."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    syllabus_id: uuid.UUID
    parent_id: Optional[uuid.UUID] = None
    title: str
    difficulty_level: int
    learning_objectives: Optional[Any] = None
    created_at: datetime


class TopicDetailRead(TopicRead):
    """Topic with its immediate subtopics included."""

    subtopics: list[TopicRead] = []


class TopicGraphResponse(BaseModel):
    """Graph representation of topics and their prerequisite edges."""

    nodes: list[TopicRead]
    edges: list[dict[str, uuid.UUID]]
