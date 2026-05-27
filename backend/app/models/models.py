"""
SQLAlchemy ORM models for the Edumin platform.

All models use:
- UUID v4 primary keys
- created_at with server-side default (func.now())
- deleted_at (nullable) for soft deletes
- Explicit ondelete behavior on all foreign keys

Groups:
  1. Curriculum Data  — Tenant, User, Syllabus, Topic, TopicPrerequisite
  2. Content Data     — ContentFile, ContentChunk
  3. Student Data     — Student, EvaluationSession
  4. Evaluation Data  — ConfidenceScore, FrictionEvent
  5. Adaptation Data  — SimplificationVersion
"""

from __future__ import annotations

import enum
import uuid
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TenantType(str, enum.Enum):
    school = "school"
    coaching = "coaching"
    developer = "developer"


class UserRole(str, enum.Enum):
    admin = "admin"
    teacher = "teacher"
    expert = "expert"


class SyllabusStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    ready = "ready"
    failed = "failed"


class ProcessingStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    done = "done"
    failed = "failed"


class SessionStatus(str, enum.Enum):
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"


class ApprovalStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


# ---------------------------------------------------------------------------
# GROUP 1 — CURRICULUM DATA
# ---------------------------------------------------------------------------


class Tenant(Base):
    """Represents a tenant (school, coaching institute, or developer)."""

    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[TenantType] = mapped_column(
        String(20), nullable=False
    )
    api_key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    approval_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    users: Mapped[list["User"]] = relationship(
        "User", back_populates="tenant", cascade="all, delete-orphan"
    )
    syllabi: Mapped[list["Syllabus"]] = relationship(
        "Syllabus", back_populates="tenant", cascade="all, delete-orphan"
    )
    students: Mapped[list["Student"]] = relationship(
        "Student", back_populates="tenant", cascade="all, delete-orphan"
    )
    content_files: Mapped[list["ContentFile"]] = relationship(
        "ContentFile", back_populates="tenant", cascade="all, delete-orphan"
    )


class User(Base):
    """Platform user (admin, teacher, or subject expert) belonging to a tenant."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(String(20), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="users")
    approved_versions: Mapped[list["SimplificationVersion"]] = relationship(
        "SimplificationVersion",
        back_populates="approver",
        foreign_keys="SimplificationVersion.approved_by",
    )

    __table_args__ = (
        Index("ix_users_tenant_id", "tenant_id"),
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
    )


class Syllabus(Base):
    """A curriculum syllabus uploaded by a tenant."""

    __tablename__ = "syllabi"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    grade_level: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[SyllabusStatus] = mapped_column(
        String(20), nullable=False, default=SyllabusStatus.pending, server_default="pending"
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="syllabi")
    topics: Mapped[list["Topic"]] = relationship(
        "Topic", back_populates="syllabus", cascade="all, delete-orphan"
    )
    content_files: Mapped[list["ContentFile"]] = relationship(
        "ContentFile", back_populates="syllabus", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_syllabi_tenant_id", "tenant_id"),)


class Topic(Base):
    """A topic or subtopic within a syllabus, with vector embedding."""

    __tablename__ = "topics"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    syllabus_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("syllabi.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    difficulty_level: Mapped[int] = mapped_column(Integer, nullable=False)
    learning_objectives: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    embedding: Mapped[Optional[list]] = mapped_column(Vector(384), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    syllabus: Mapped["Syllabus"] = relationship("Syllabus", back_populates="topics")
    children: Mapped[list["Topic"]] = relationship(
        "Topic",
        back_populates="parent",
        foreign_keys=[parent_id],
        cascade="all, delete-orphan",
    )
    parent: Mapped[Optional["Topic"]] = relationship(
        "Topic",
        back_populates="children",
        foreign_keys=[parent_id],
        remote_side="Topic.id",
    )
    prerequisites: Mapped[list["TopicPrerequisite"]] = relationship(
        "TopicPrerequisite",
        back_populates="topic",
        foreign_keys="TopicPrerequisite.topic_id",
        cascade="all, delete-orphan",
    )
    required_by: Mapped[list["TopicPrerequisite"]] = relationship(
        "TopicPrerequisite",
        back_populates="prerequisite",
        foreign_keys="TopicPrerequisite.prerequisite_id",
        cascade="all, delete-orphan",
    )
    content_chunks: Mapped[list["ContentChunk"]] = relationship(
        "ContentChunk", back_populates="topic"
    )
    evaluation_sessions: Mapped[list["EvaluationSession"]] = relationship(
        "EvaluationSession", back_populates="topic"
    )
    confidence_scores: Mapped[list["ConfidenceScore"]] = relationship(
        "ConfidenceScore", back_populates="topic"
    )
    friction_events: Mapped[list["FrictionEvent"]] = relationship(
        "FrictionEvent", back_populates="topic"
    )
    simplification_versions: Mapped[list["SimplificationVersion"]] = relationship(
        "SimplificationVersion", back_populates="topic", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_topics_syllabus_id", "syllabus_id"),)


class TopicPrerequisite(Base):
    """Prerequisite relationship between two topics (composite PK)."""

    __tablename__ = "topic_prerequisites"

    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        primary_key=True,
    )
    prerequisite_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # Relationships
    topic: Mapped["Topic"] = relationship(
        "Topic",
        back_populates="prerequisites",
        foreign_keys=[topic_id],
    )
    prerequisite: Mapped["Topic"] = relationship(
        "Topic",
        back_populates="required_by",
        foreign_keys=[prerequisite_id],
    )


# ---------------------------------------------------------------------------
# GROUP 2 — CONTENT DATA
# ---------------------------------------------------------------------------


class ContentFile(Base):
    """A file uploaded for a syllabus (PDF, DOCX, TXT)."""

    __tablename__ = "content_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    syllabus_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("syllabi.id", ondelete="CASCADE"),
        nullable=False,
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(1000), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        String(20),
        nullable=False,
        default=ProcessingStatus.pending,
        server_default="pending",
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    syllabus: Mapped["Syllabus"] = relationship("Syllabus", back_populates="content_files")
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="content_files")
    chunks: Mapped[list["ContentChunk"]] = relationship(
        "ContentChunk", back_populates="file", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_content_files_tenant_id", "tenant_id"),
        Index("ix_content_files_syllabus_id", "syllabus_id"),
    )


class ContentChunk(Base):
    """A text chunk extracted from a content file, with vector embedding."""

    __tablename__ = "content_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("content_files.id", ondelete="CASCADE"),
        nullable=False,
    )
    topic_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
    )
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding: Mapped[Optional[list]] = mapped_column(Vector(384), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    file: Mapped["ContentFile"] = relationship("ContentFile", back_populates="chunks")
    topic: Mapped[Optional["Topic"]] = relationship("Topic", back_populates="content_chunks")

    __table_args__ = (Index("ix_content_chunks_topic_id", "topic_id"),)


# ---------------------------------------------------------------------------
# GROUP 3 — STUDENT DATA
# ---------------------------------------------------------------------------


class Student(Base):
    """A student belonging to a tenant, identified by an external ID."""

    __tablename__ = "students"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="students")
    evaluation_sessions: Mapped[list["EvaluationSession"]] = relationship(
        "EvaluationSession", back_populates="student", cascade="all, delete-orphan"
    )
    confidence_scores: Mapped[list["ConfidenceScore"]] = relationship(
        "ConfidenceScore", back_populates="student"
    )
    friction_events: Mapped[list["FrictionEvent"]] = relationship(
        "FrictionEvent", back_populates="student"
    )

    __table_args__ = (
        Index("ix_students_tenant_id", "tenant_id"),
        UniqueConstraint("tenant_id", "external_id", name="uq_students_tenant_external_id"),
    )


class EvaluationSession(Base):
    """A Feynman-technique evaluation session for a student on a topic."""

    __tablename__ = "evaluation_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    feynman_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    interaction_signals: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    status: Mapped[SessionStatus] = mapped_column(
        String(20),
        nullable=False,
        default=SessionStatus.pending,
        server_default="pending",
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    student: Mapped["Student"] = relationship("Student", back_populates="evaluation_sessions")
    topic: Mapped["Topic"] = relationship("Topic", back_populates="evaluation_sessions")
    confidence_scores: Mapped[list["ConfidenceScore"]] = relationship(
        "ConfidenceScore", back_populates="session", cascade="all, delete-orphan"
    )
    friction_events: Mapped[list["FrictionEvent"]] = relationship(
        "FrictionEvent", back_populates="session", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_evaluation_sessions_student_id", "student_id"),
        Index("ix_evaluation_sessions_topic_id", "topic_id"),
    )


# ---------------------------------------------------------------------------
# GROUP 4 — EVALUATION DATA
# ---------------------------------------------------------------------------


class ConfidenceScore(Base):
    """Composite confidence score computed for a student's evaluation session."""

    __tablename__ = "confidence_scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    semantic_score: Mapped[float] = mapped_column(Float, nullable=False)
    test_score: Mapped[float] = mapped_column(Float, nullable=False)
    consistency_score: Mapped[float] = mapped_column(Float, nullable=False)
    friction_score: Mapped[float] = mapped_column(Float, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    session: Mapped["EvaluationSession"] = relationship(
        "EvaluationSession", back_populates="confidence_scores"
    )
    topic: Mapped["Topic"] = relationship("Topic", back_populates="confidence_scores")
    student: Mapped["Student"] = relationship("Student", back_populates="confidence_scores")

    __table_args__ = (
        Index("ix_confidence_scores_student_id", "student_id"),
        Index("ix_confidence_scores_topic_id", "topic_id"),
        Index("ix_confidence_scores_session_id", "session_id"),
    )


class FrictionEvent(Base):
    """A detected learning friction event for a student on a topic."""

    __tablename__ = "friction_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
    )
    friction_score: Mapped[float] = mapped_column(Float, nullable=False)
    affected_subtopics: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_stage: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Relationships
    session: Mapped["EvaluationSession"] = relationship(
        "EvaluationSession", back_populates="friction_events"
    )
    topic: Mapped["Topic"] = relationship("Topic", back_populates="friction_events")
    student: Mapped["Student"] = relationship("Student", back_populates="friction_events")

    __table_args__ = (
        Index("ix_friction_events_student_id", "student_id"),
        Index("ix_friction_events_topic_id", "topic_id"),
        Index("ix_friction_events_session_id", "session_id"),
    )


# ---------------------------------------------------------------------------
# GROUP 5 — ADAPTATION DATA
# ---------------------------------------------------------------------------


class SimplificationVersion(Base):
    """A simplified version of a topic's content at a specific adaptation stage."""

    __tablename__ = "simplification_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    stage: Mapped[int] = mapped_column(Integer, nullable=False)
    simplified_content: Mapped[str] = mapped_column(Text, nullable=False)
    generated_by: Mapped[str] = mapped_column(String(255), nullable=False)
    approval_status: Mapped[ApprovalStatus] = mapped_column(
        String(20),
        nullable=False,
        default=ApprovalStatus.pending,
        server_default="pending",
    )
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_reusable: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    reuse_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    diff_from_original: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    topic: Mapped["Topic"] = relationship(
        "Topic", back_populates="simplification_versions"
    )
    approver: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="approved_versions",
        foreign_keys=[approved_by],
    )

    __table_args__ = (Index("ix_simplification_versions_topic_id", "topic_id"),)
