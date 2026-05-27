"""
Authentication endpoints.

Routes:
  POST /auth/token    — OAuth2 password flow; returns a JWT token pair
  POST /auth/refresh  — Exchange a refresh token for a new token pair
  POST /auth/register — Register a new platform user
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    verify_token,
)
from app.core.database import get_db
from app.schemas.auth import RefreshRequest, TokenResponse, UserCreate, UserRead
from app.services.user_service import (
    AuthenticationError,
    UserAlreadyExistsError,
    UserNotFoundError,
    UserService,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /token
# ---------------------------------------------------------------------------


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="Obtain a JWT token pair via OAuth2 password flow",
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Authenticate with email + password and receive an access/refresh token pair.

    The ``username`` field of the OAuth2 form is treated as the user's email.
    A ``tenant_id`` query parameter is required to scope the lookup.
    """
    # OAuth2PasswordRequestForm does not carry tenant_id; callers must pass it
    # as a form extra field or we derive it from the username domain.
    # For now we require it as a client_id field (standard OAuth2 extension).
    tenant_id_raw: str = form_data.client_id or ""
    try:
        tenant_id = uuid.UUID(tenant_id_raw)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="client_id must be a valid tenant UUID",
        )

    service = UserService(db)
    try:
        user = await service.authenticate(
            email=form_data.username,
            password=form_data.password,
            tenant_id=tenant_id,
        )
    except (UserNotFoundError, AuthenticationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = {
        "sub": str(user.id),
        "tenant_id": str(user.tenant_id),
        "role": user.role.value,
    }
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


# ---------------------------------------------------------------------------
# POST /refresh
# ---------------------------------------------------------------------------


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh an access token using a refresh token",
)
async def refresh_token(body: RefreshRequest) -> TokenResponse:
    """
    Verify the supplied refresh token and issue a new token pair.
    """
    try:
        payload = verify_token(body.refresh_token)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type — expected refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_data = {
        "sub": payload["sub"],
        "tenant_id": payload["tenant_id"],
        "role": payload["role"],
    }
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


# ---------------------------------------------------------------------------
# POST /register
# ---------------------------------------------------------------------------


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new platform user",
)
async def register(
    body: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> UserRead:
    """
    Create a new user account.  Returns the created user (without password).
    """
    service = UserService(db)
    try:
        user = await service.register(body)
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    return UserRead.model_validate(user)
