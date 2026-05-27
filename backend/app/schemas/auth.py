"""
Pydantic v2 schemas for authentication and user management.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.models import UserRole


# ---------------------------------------------------------------------------
# Auth schemas
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    """Credentials submitted to obtain a token pair."""

    username: EmailStr
    password: str


class TokenResponse(BaseModel):
    """JWT token pair returned after successful authentication."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    """Payload for refreshing an access token."""

    refresh_token: str


# ---------------------------------------------------------------------------
# User schemas
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    """Payload for creating a new platform user."""

    email: EmailStr
    password: str
    role: UserRole
    tenant_id: uuid.UUID


class UserRead(BaseModel):
    """Public representation of a platform user."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: UserRole
    tenant_id: uuid.UUID
    created_at: datetime
