"""
Edumin ORM models package.

Re-exports all SQLAlchemy models so they can be imported from app.models directly,
and ensures Alembic autogenerate can discover every table via Base.metadata.
"""

from app.models.models import (
    ApprovalStatus,
    ConfidenceScore,
    ContentChunk,
    ContentFile,
    EvaluationSession,
    FrictionEvent,
    ProcessingStatus,
    SessionStatus,
    SimplificationVersion,
    Student,
    Syllabus,
    SyllabusStatus,
    Tenant,
    TenantType,
    Topic,
    TopicPrerequisite,
    User,
    UserRole,
)

__all__ = [
    # Enums
    "TenantType",
    "UserRole",
    "SyllabusStatus",
    "ProcessingStatus",
    "SessionStatus",
    "ApprovalStatus",
    # Models — Group 1: Curriculum
    "Tenant",
    "User",
    "Syllabus",
    "Topic",
    "TopicPrerequisite",
    # Models — Group 2: Content
    "ContentFile",
    "ContentChunk",
    # Models — Group 3: Student
    "Student",
    "EvaluationSession",
    # Models — Group 4: Evaluation
    "ConfidenceScore",
    "FrictionEvent",
    # Models — Group 5: Adaptation
    "SimplificationVersion",
]
