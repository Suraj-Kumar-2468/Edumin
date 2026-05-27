"""
Tenant service — creation, retrieval, update, and API key management.

API keys are generated as URL-safe random tokens. Only the bcrypt hash is
stored; the plain-text key is returned once at creation / regeneration and
never persisted.
"""

from __future__ import annotations

import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_password_hash
from app.models.models import Tenant
from app.schemas.tenant import TenantCreate, TenantUpdate


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class TenantNotFoundError(Exception):
    """Raised when a tenant cannot be found for the given ID."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class TenantService:
    """Handles all tenant-related business logic."""

    # Number of random bytes used to generate an API key (yields ~43 chars
    # when base64url-encoded by secrets.token_urlsafe).
    _API_KEY_BYTES: int = 32

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _generate_api_key(self) -> tuple[str, str]:
        """
        Generate a new API key.

        Returns
        -------
        tuple[str, str]
            ``(plain_key, hashed_key)`` — store only the hash.
        """
        plain_key = secrets.token_urlsafe(self._API_KEY_BYTES)
        hashed_key = get_password_hash(plain_key)
        return plain_key, hashed_key

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def create(self, data: TenantCreate) -> tuple[Tenant, str]:
        """
        Register a new tenant and generate its initial API key.

        Parameters
        ----------
        data:
            Validated ``TenantCreate`` payload.

        Returns
        -------
        tuple[Tenant, str]
            The persisted tenant ORM instance and the plain-text API key.
            The plain key is returned **once** and never stored.
        """
        plain_key, hashed_key = self._generate_api_key()
        tenant = Tenant(
            id=uuid.uuid4(),
            name=data.name,
            type=data.type,
            approval_required=data.approval_required,
            api_key_hash=hashed_key,
        )
        self.db.add(tenant)
        await self.db.flush()
        return tenant, plain_key

    async def update(self, tenant_id: uuid.UUID, data: TenantUpdate) -> Tenant:
        """
        Apply a partial update to an existing tenant.

        Parameters
        ----------
        tenant_id:
            UUID of the tenant to update.
        data:
            Partial ``TenantUpdate`` payload (only non-None fields are applied).

        Returns
        -------
        Tenant
            The updated ORM instance.

        Raises
        ------
        TenantNotFoundError
            If no tenant with the given ID exists.
        """
        tenant = await self.get(tenant_id)
        update_data = data.model_dump(exclude_none=True)
        for field, value in update_data.items():
            setattr(tenant, field, value)
        await self.db.flush()
        return tenant

    async def regenerate_api_key(self, tenant_id: uuid.UUID) -> str:
        """
        Replace the tenant's API key with a freshly generated one.

        Parameters
        ----------
        tenant_id:
            UUID of the tenant.

        Returns
        -------
        str
            The new plain-text API key (returned once; only the hash is stored).

        Raises
        ------
        TenantNotFoundError
            If no tenant with the given ID exists.
        """
        tenant = await self.get(tenant_id)
        plain_key, hashed_key = self._generate_api_key()
        tenant.api_key_hash = hashed_key
        await self.db.flush()
        return plain_key

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def get(self, tenant_id: uuid.UUID) -> Tenant:
        """
        Fetch a tenant by primary key.

        Parameters
        ----------
        tenant_id:
            UUID of the tenant.

        Returns
        -------
        Tenant

        Raises
        ------
        TenantNotFoundError
            If no matching tenant exists.
        """
        stmt = (
            select(Tenant)
            .where(Tenant.id == tenant_id)
            .where(Tenant.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        tenant = result.scalar_one_or_none()
        if tenant is None:
            raise TenantNotFoundError(f"Tenant '{tenant_id}' not found.")
        return tenant
