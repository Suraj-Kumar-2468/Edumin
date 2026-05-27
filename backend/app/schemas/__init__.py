"""
Pydantic v2 schema package for the Edumin platform.

Re-exports all public schemas for convenient import:
    from app.schemas import UserRead, TenantCreate, ...
"""

from app.schemas.adaptation import (
    ApprovalRequest,
    SimplificationListResponse,
    SimplificationVersionRead,
    SimplifyRequest,
)
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserCreate,
    UserRead,
)
from app.schemas.curriculum import (
    SyllabusCreate,
    SyllabusRead,
    TopicDetailRead,
    TopicGraphResponse,
    TopicRead,
)
from app.schemas.evaluation import (
    ConfidenceScoreRead,
    EvaluationRequest,
    EvaluationResultResponse,
    FrictionEventRead,
    InteractionSignals,
    SessionCreate,
    SessionRead,
)
from app.schemas.tenant import (
    ApiKeyResponse,
    TenantCreate,
    TenantRead,
    TenantUpdate,
)

__all__ = [
    # auth
    "LoginRequest",
    "RefreshRequest",
    "TokenResponse",
    "UserCreate",
    "UserRead",
    # tenant
    "ApiKeyResponse",
    "TenantCreate",
    "TenantRead",
    "TenantUpdate",
    # curriculum
    "SyllabusCreate",
    "SyllabusRead",
    "TopicDetailRead",
    "TopicGraphResponse",
    "TopicRead",
    # evaluation
    "ConfidenceScoreRead",
    "EvaluationRequest",
    "EvaluationResultResponse",
    "FrictionEventRead",
    "InteractionSignals",
    "SessionCreate",
    "SessionRead",
    # adaptation
    "ApprovalRequest",
    "SimplificationListResponse",
    "SimplificationVersionRead",
    "SimplifyRequest",
]
