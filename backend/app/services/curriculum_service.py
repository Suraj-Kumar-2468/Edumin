"""
Curriculum service — syllabus and topic management.

All queries are tenant-scoped. The topic graph is assembled by fetching all
topics for a syllabus together with their prerequisite edges, then returning
them as a ``TopicGraphResponse``.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import Syllabus, Topic, TopicPrerequisite
from app.schemas.curriculum import SyllabusCreate, TopicGraphResponse, TopicRead


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class SyllabusNotFoundError(Exception):
    """Raised when a syllabus cannot be found for the given criteria."""


class TopicNotFoundError(Exception):
    """Raised when a topic cannot be found for the given criteria."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class CurriculumService:
    """Handles all curriculum-related business logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Syllabus operations
    # ------------------------------------------------------------------

    async def list_syllabi(self, tenant_id: uuid.UUID) -> list[Syllabus]:
        """
        Return all non-deleted syllabi for a tenant.

        Parameters
        ----------
        tenant_id:
            Tenant scope.

        Returns
        -------
        list[Syllabus]
        """
        stmt = (
            select(Syllabus)
            .where(Syllabus.tenant_id == tenant_id)
            .where(Syllabus.deleted_at.is_(None))
            .order_by(Syllabus.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_syllabus(
        self, syllabus_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Syllabus:
        """
        Fetch a single syllabus by ID, scoped to the tenant.

        Parameters
        ----------
        syllabus_id:
            UUID of the syllabus.
        tenant_id:
            Tenant scope — prevents cross-tenant access.

        Returns
        -------
        Syllabus

        Raises
        ------
        SyllabusNotFoundError
            If no matching syllabus exists.
        """
        stmt = (
            select(Syllabus)
            .where(Syllabus.id == syllabus_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(Syllabus.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        syllabus = result.scalar_one_or_none()
        if syllabus is None:
            raise SyllabusNotFoundError(f"Syllabus '{syllabus_id}' not found.")
        return syllabus

    async def create_syllabus(self, data: SyllabusCreate) -> Syllabus:
        """
        Create a new syllabus record.

        Parameters
        ----------
        data:
            Validated ``SyllabusCreate`` payload.

        Returns
        -------
        Syllabus
            The newly created ORM instance.
        """
        syllabus = Syllabus(
            id=uuid.uuid4(),
            tenant_id=data.tenant_id,
            title=data.title,
            subject=data.subject,
            grade_level=data.grade_level,
        )
        self.db.add(syllabus)
        await self.db.flush()
        return syllabus

    # ------------------------------------------------------------------
    # Topic operations
    # ------------------------------------------------------------------

    async def get_topic_graph(
        self, syllabus_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> TopicGraphResponse:
        """
        Build and return the full topic graph for a syllabus.

        Verifies that the syllabus belongs to the tenant, then fetches all
        topics and prerequisite edges, returning them as a
        ``TopicGraphResponse``.

        Parameters
        ----------
        syllabus_id:
            UUID of the syllabus.
        tenant_id:
            Tenant scope.

        Returns
        -------
        TopicGraphResponse
            ``nodes`` — all topics; ``edges`` — prerequisite pairs.

        Raises
        ------
        SyllabusNotFoundError
            If the syllabus does not exist or does not belong to the tenant.
        """
        # Verify tenant ownership of the syllabus
        await self.get_syllabus(syllabus_id, tenant_id)

        # Fetch all topics for the syllabus
        topic_stmt = (
            select(Topic)
            .where(Topic.syllabus_id == syllabus_id)
            .where(Topic.deleted_at.is_(None))
            .order_by(Topic.created_at)
        )
        topic_result = await self.db.execute(topic_stmt)
        topics = list(topic_result.scalars().all())

        topic_ids = [t.id for t in topics]

        # Fetch prerequisite edges for those topics
        edges: list[dict[str, uuid.UUID]] = []
        if topic_ids:
            prereq_stmt = select(TopicPrerequisite).where(
                TopicPrerequisite.topic_id.in_(topic_ids)
            )
            prereq_result = await self.db.execute(prereq_stmt)
            edges = [
                {"topic_id": row.topic_id, "prerequisite_id": row.prerequisite_id}
                for row in prereq_result.scalars().all()
            ]

        nodes = [TopicRead.model_validate(t) for t in topics]
        return TopicGraphResponse(nodes=nodes, edges=edges)

    async def get_topic(
        self, topic_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> Topic:
        """
        Fetch a single topic, verifying it belongs to the tenant via its syllabus.

        Parameters
        ----------
        topic_id:
            UUID of the topic.
        tenant_id:
            Tenant scope.

        Returns
        -------
        Topic

        Raises
        ------
        TopicNotFoundError
            If no matching topic exists or it does not belong to the tenant.
        """
        stmt = (
            select(Topic)
            .join(Syllabus, Topic.syllabus_id == Syllabus.id)
            .where(Topic.id == topic_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(Topic.deleted_at.is_(None))
            .where(Syllabus.deleted_at.is_(None))
            .options(selectinload(Topic.children))
        )
        result = await self.db.execute(stmt)
        topic = result.scalar_one_or_none()
        if topic is None:
            raise TopicNotFoundError(f"Topic '{topic_id}' not found.")
        return topic
