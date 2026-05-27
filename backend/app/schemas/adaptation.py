"""
Pydantic v2 schemas for content adaptation and simplification.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict

from app.models.models import ApprovalStatus


# ---------------------------------------------------------------------------
# Simplification request schemas
# ---------------------------------------------------------------------------


class SimplifyRequest(BaseModel):
    """Payload for requesting a simplified version of a topic."""

    topic_id: uuid.UUID
    force_regenerate: bool = False


# ---------------------------------------------------------------------------
# Simplification version schemas
# ---------------------------------------------------------------------------


class SimplificationVersionRead(BaseModel):
    """Public representation of a single simplification version."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    topic_id: uuid.UUID
    stage: int
    simplified_content: str
    generated_by: str
    approval_status: ApprovalStatus
    approved_by: Optional[uuid.UUID] = None
    is_reusable: bool
    reuse_count: int
    diff_from_original: Optional[Any] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Approval schemas
# ---------------------------------------------------------------------------


class ApprovalRequest(BaseModel):
    """Payload for approving or rejecting a simplification version."""

    notes: Optional[str] = None


# ---------------------------------------------------------------------------
# List / aggregate schemas
# ---------------------------------------------------------------------------


class SimplificationListResponse(BaseModel):
    """All simplification versions for a given topic."""

    topic_id: uuid.UUID
    versions: list[SimplificationVersionRead]
