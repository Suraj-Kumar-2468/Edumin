"""
Pydantic v2 schemas for tenant management.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.models import TenantType


# ---------------------------------------------------------------------------
# Tenant schemas
# ---------------------------------------------------------------------------


class TenantCreate(BaseModel):
    """Payload for registering a new tenant."""

    name: str
    type: TenantType
    approval_required: bool = False


class TenantRead(BaseModel):
    """Public representation of a tenant."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    type: TenantType
    approval_required: bool
    created_at: datetime


class TenantUpdate(BaseModel):
    """Partial update payload for a tenant."""

    name: Optional[str] = None
    approval_required: Optional[bool] = None


# ---------------------------------------------------------------------------
# API key schemas
# ---------------------------------------------------------------------------


class ApiKeyResponse(BaseModel):
    """Plain-text API key returned once at tenant creation.

    The raw key is never stored; only its hash is persisted.
    """

    api_key: str
