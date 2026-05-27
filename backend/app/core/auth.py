"""
JWT authentication helpers and FastAPI security dependencies.

Provides:
  - OAuth2PasswordBearer scheme pointing to /api/v1/auth/token
  - create_access_token  — mint a short-lived access JWT
  - create_refresh_token — mint a long-lived refresh JWT
  - verify_token         — decode and validate a JWT, raise 401 on failure
  - get_password_hash    — bcrypt-hash a plain-text password
  - verify_password      — compare a plain-text password against its hash
  - get_current_user     — FastAPI dependency that extracts the current user
                           from the Authorization header
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# ---------------------------------------------------------------------------
# OAuth2 scheme
# ---------------------------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def get_password_hash(password: str) -> str:
    """Return the bcrypt hash of *password*."""
    return _pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return ``True`` if *plain_password* matches *hashed_password*."""
    return _pwd_context.verify(plain_password, hashed_password)


# ---------------------------------------------------------------------------
# Token creation
# ---------------------------------------------------------------------------

def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.

    Parameters
    ----------
    data:
        Payload data.  Must contain at least ``sub`` (user id),
        ``tenant_id``, and ``role``.
    expires_delta:
        Custom lifetime.  Defaults to ``settings.ACCESS_TOKEN_EXPIRE_MINUTES``.

    Returns
    -------
    str
        Encoded JWT string.
    """
    expire = datetime.now(tz=timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {**data, "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(data: dict[str, Any]) -> str:
    """
    Create a signed JWT refresh token.

    Parameters
    ----------
    data:
        Payload data.  Must contain at least ``sub`` (user id),
        ``tenant_id``, and ``role``.

    Returns
    -------
    str
        Encoded JWT string.
    """
    expire = datetime.now(tz=timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload: dict[str, Any] = {**data, "exp": expire, "type": "refresh"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# ---------------------------------------------------------------------------
# Token verification
# ---------------------------------------------------------------------------

def verify_token(token: str) -> dict[str, Any]:
    """
    Decode and validate *token*.

    Parameters
    ----------
    token:
        Raw JWT string.

    Returns
    -------
    dict[str, Any]
        Decoded token payload.

    Raises
    ------
    HTTPException (401)
        If the token is expired, malformed, or otherwise invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except JWTError:
        raise credentials_exception

    # Ensure the mandatory claims are present
    if payload.get("sub") is None:
        raise credentials_exception

    return payload


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> dict[str, Any]:
    """
    FastAPI dependency that extracts and validates the current user from the
    ``Authorization: Bearer <token>`` header.

    Parameters
    ----------
    token:
        JWT string injected by the ``OAuth2PasswordBearer`` scheme.

    Returns
    -------
    dict[str, Any]
        Decoded token payload containing ``sub``, ``tenant_id``, ``role``,
        ``exp``, and ``type``.

    Raises
    ------
    HTTPException (401)
        If the token is missing, expired, or invalid.
    HTTPException (401)
        If the token type is not ``"access"``.
    """
    payload = verify_token(token)

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload
