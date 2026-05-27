"""
Pydantic v2 schemas for evaluation sessions and scoring.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.models import SessionStatus
from app.schemas.curriculum import TopicRead  # noqa: F401 — re-exported for convenience


# ---------------------------------------------------------------------------
# Interaction signal schemas
# ---------------------------------------------------------------------------


class InteractionSignals(BaseModel):
    """Raw behavioural signals captured during a Feynman-technique session."""

    retries: int
    pauses_ms: list[int]
    backspace_count: int
    revision_count: int
    time_on_topic_seconds: float


# ---------------------------------------------------------------------------
# Session schemas
# ---------------------------------------------------------------------------


class SessionCreate(BaseModel):
    """Payload for opening a new evaluation session."""

    student_id: uuid.UUID
    topic_id: uuid.UUID


class SessionRead(BaseModel):
    """Public representation of an evaluation session."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    topic_id: uuid.UUID
    status: SessionStatus
    created_at: datetime


# ---------------------------------------------------------------------------
# Evaluation request / result schemas
# ---------------------------------------------------------------------------


class EvaluationRequest(BaseModel):
    """Payload submitted to trigger scoring for a session."""

    feynman_response: str
    interaction_signals: InteractionSignals
    test_score: float = Field(..., ge=0.0, le=1.0)


class ConfidenceScoreRead(BaseModel):
    """Computed composite confidence score for a session."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    topic_id: uuid.UUID
    student_id: uuid.UUID
    semantic_score: float
    test_score: float
    consistency_score: float
    friction_score: float
    composite_score: float
    reasoning: str
    created_at: datetime


class FrictionEventRead(BaseModel):
    """A detected learning friction event."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    topic_id: uuid.UUID
    student_id: uuid.UUID
    friction_score: float
    affected_subtopics: Optional[Any] = None
    reasoning: str
    recommended_stage: int
    created_at: datetime


class EvaluationResultResponse(BaseModel):
    """Aggregated result returned after processing an evaluation request."""

    session: SessionRead
    confidence_score: ConfidenceScoreRead
    friction_events: list[FrictionEventRead]
