"""
User service — registration, authentication, and lookup.

All database queries are tenant-scoped. Passwords are hashed with bcrypt
via the helpers in app.core.auth. Raw exceptions are never propagated to
callers; domain-specific exceptions are raised instead.
"""

from __future__ import annotations

import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_password_hash, verify_password
from app.models.models import User
from app.schemas.auth import UserCreate


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class UserNotFoundError(Exception):
    """Raised when a user cannot be found for the given criteria."""


class UserAlreadyExistsError(Exception):
    """Raised when a user with the same email already exists in the tenant."""


class AuthenticationError(Exception):
    """Raised when credentials are invalid or the user is not found."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class UserService:
    """Handles all user-related business logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def register(self, data: UserCreate) -> User:
        """
        Create a new platform user.

        Hashes the plain-text password and enforces email uniqueness within
        the tenant before persisting the record.

        Parameters
        ----------
        data:
            Validated ``UserCreate`` payload.

        Returns
        -------
        User
            The newly created ORM instance (not yet expired).

        Raises
        ------
        UserAlreadyExistsError
            If a user with the same email already exists for the tenant.
        """
        # Check uniqueness within the tenant
        existing = await self.get_by_email(data.email, data.tenant_id)
        if existing is not None:
            raise UserAlreadyExistsError(
                f"A user with email '{data.email}' already exists in this tenant."
            )

        hashed_pw = get_password_hash(data.password)
        user = User(
            id=uuid.uuid4(),
            tenant_id=data.tenant_id,
            email=data.email,
            hashed_password=hashed_pw,
            role=data.role,
        )
        self.db.add(user)
        try:
            await self.db.flush()
        except IntegrityError:
            await self.db.rollback()
            raise UserAlreadyExistsError(
                f"A user with email '{data.email}' already exists in this tenant."
            )
        return user

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def authenticate(
        self, email: str, password: str, tenant_id: uuid.UUID
    ) -> User:
        """
        Verify credentials and return the matching user.

        Parameters
        ----------
        email:
            The user's email address.
        password:
            Plain-text password to verify.
        tenant_id:
            Tenant scope for the lookup.

        Returns
        -------
        User
            The authenticated user.

        Raises
        ------
        AuthenticationError
            If no user is found or the password does not match.
        """
        user = await self.get_by_email(email, tenant_id)
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthenticationError("Invalid email or password.")
        return user

    async def get_by_id(self, user_id: uuid.UUID, tenant_id: uuid.UUID) -> User:
        """
        Fetch a user by primary key, scoped to the tenant.

        Parameters
        ----------
        user_id:
            The user's UUID.
        tenant_id:
            Tenant scope — prevents cross-tenant access.

        Returns
        -------
        User

        Raises
        ------
        UserNotFoundError
            If no matching user exists.
        """
        stmt = (
            select(User)
            .where(User.id == user_id)
            .where(User.tenant_id == tenant_id)
            .where(User.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            raise UserNotFoundError(f"User '{user_id}' not found.")
        return user

    async def get_by_email(
        self, email: str, tenant_id: uuid.UUID
    ) -> Optional[User]:
        """
        Fetch a user by email within a tenant.

        Returns ``None`` if no match is found (does not raise).

        Parameters
        ----------
        email:
            Email address to look up.
        tenant_id:
            Tenant scope.

        Returns
        -------
        User | None
        """
        stmt = (
            select(User)
            .where(User.email == email)
            .where(User.tenant_id == tenant_id)
            .where(User.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
