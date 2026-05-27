"""
Tenant management endpoints.

Routes:
  POST   /tenants/                          — Create a new tenant
  GET    /tenants/{tenant_id}               — Retrieve a tenant
  PATCH  /tenants/{tenant_id}               — Update a tenant
  POST   /tenants/{tenant_id}/regenerate-api-key — Rotate the API key
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.schemas.tenant import ApiKeyResponse, TenantCreate, TenantRead, TenantUpdate
from app.services.tenant_service import TenantNotFoundError, TenantService

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /
# ---------------------------------------------------------------------------


@router.post(
    "/",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new tenant and receive its initial API key",
)
async def create_tenant(
    body: TenantCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict:
    """
    Create a new tenant.  Returns both the tenant record and the plain-text
    API key (shown once — store it securely).
    """
    service = TenantService(db)
    tenant, plain_key = await service.create(body)
    return {
        "tenant": TenantRead.model_validate(tenant).model_dump(),
        "api_key": plain_key,
    }


# ---------------------------------------------------------------------------
# GET /{tenant_id}
# ---------------------------------------------------------------------------


@router.get(
    "/{tenant_id}",
    response_model=TenantRead,
    summary="Retrieve a tenant by ID",
)
async def get_tenant(
    tenant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TenantRead:
    """Return the tenant record for the given ID."""
    service = TenantService(db)
    try:
        tenant = await service.get(tenant_id)
    except TenantNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return TenantRead.model_validate(tenant)


# ---------------------------------------------------------------------------
# PATCH /{tenant_id}
# ---------------------------------------------------------------------------


@router.patch(
    "/{tenant_id}",
    response_model=TenantRead,
    summary="Partially update a tenant",
)
async def update_tenant(
    tenant_id: uuid.UUID,
    body: TenantUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> TenantRead:
    """Apply a partial update to the tenant record."""
    service = TenantService(db)
    try:
        tenant = await service.update(tenant_id, body)
    except TenantNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return TenantRead.model_validate(tenant)


# ---------------------------------------------------------------------------
# POST /{tenant_id}/regenerate-api-key
# ---------------------------------------------------------------------------


@router.post(
    "/{tenant_id}/regenerate-api-key",
    response_model=ApiKeyResponse,
    summary="Rotate the API key for a tenant",
)
async def regenerate_api_key(
    tenant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> ApiKeyResponse:
    """Generate a new API key for the tenant.  The old key is immediately invalidated."""
    service = TenantService(db)
    try:
        plain_key = await service.regenerate_api_key(tenant_id)
    except TenantNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
    return ApiKeyResponse(api_key=plain_key)
