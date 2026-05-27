"""
Adaptation service — simplification version lifecycle.

``trigger_simplification`` creates pending ``SimplificationVersion`` records
for all four adaptation stages and is designed to hand off to a Celery task
for actual LLM-based content generation. Approval and rejection update the
``approval_status`` field and record the approver.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import ApprovalStatus, SimplificationVersion, Topic
from app.schemas.adaptation import (
    ApprovalRequest,
    SimplificationListResponse,
    SimplificationVersionRead,
    SimplifyRequest,
)


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class VersionNotFoundError(Exception):
    """Raised when a SimplificationVersion cannot be found."""


class VersionAlreadyProcessedError(Exception):
    """Raised when an approve/reject action is attempted on a non-pending version."""


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# The four adaptation stages defined by the Edumin platform.
_SIMPLIFICATION_STAGES: list[int] = [1, 2, 3, 4]


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class AdaptationService:
    """Handles simplification version creation, listing, and approval workflow."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    async def _get_version(
        self, version_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> SimplificationVersion:
        """
        Fetch a SimplificationVersion, verifying tenant ownership via the topic.

        Raises
        ------
        VersionNotFoundError
        """
        from app.models.models import Syllabus  # local import to avoid circular refs

        stmt = (
            select(SimplificationVersion)
            .join(Topic, SimplificationVersion.topic_id == Topic.id)
            .join(Syllabus, Topic.syllabus_id == Syllabus.id)
            .where(SimplificationVersion.id == version_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(SimplificationVersion.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        version = result.scalar_one_or_none()
        if version is None:
            raise VersionNotFoundError(
                f"SimplificationVersion '{version_id}' not found."
            )
        return version

    async def _topic_belongs_to_tenant(
        self, topic_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> bool:
        """Return True if the topic's syllabus belongs to the tenant."""
        from app.models.models import Syllabus  # local import to avoid circular refs

        stmt = (
            select(Topic.id)
            .join(Syllabus, Topic.syllabus_id == Syllabus.id)
            .where(Topic.id == topic_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(Topic.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def trigger_simplification(
        self, data: SimplifyRequest, tenant_id: uuid.UUID
    ) -> SimplificationVersion:
        """
        Initiate the simplification pipeline for a topic.

        Checks whether a reusable version already exists (stub — always
        creates new versions for now). Creates pending
        ``SimplificationVersion`` records for stages 1–4 and queues a
        Celery task (stub).

        Parameters
        ----------
        data:
            Validated ``SimplifyRequest`` payload.
        tenant_id:
            Tenant scope.

        Returns
        -------
        SimplificationVersion
            The stage-1 version record (the entry point of the pipeline).

        Raises
        ------
        VersionNotFoundError
            If the topic does not belong to the tenant.
        """
        if not await self._topic_belongs_to_tenant(data.topic_id, tenant_id):
            raise VersionNotFoundError(
                f"Topic '{data.topic_id}' not found for this tenant."
            )

        # Stub: check for reusable version (always regenerates unless
        # force_regenerate=False and a reusable version exists).
        if not data.force_regenerate:
            existing_stmt = (
                select(SimplificationVersion)
                .where(SimplificationVersion.topic_id == data.topic_id)
                .where(SimplificationVersion.is_reusable.is_(True))
                .where(SimplificationVersion.approval_status == ApprovalStatus.approved)
                .where(SimplificationVersion.deleted_at.is_(None))
                .order_by(SimplificationVersion.stage, SimplificationVersion.created_at.desc())
                .limit(1)
            )
            existing_result = await self.db.execute(existing_stmt)
            existing = existing_result.scalar_one_or_none()
            if existing is not None:
                # Increment reuse counter and return the existing version
                existing.reuse_count += 1
                await self.db.flush()
                return existing

        # Create pending versions for all four stages
        stage_versions: list[SimplificationVersion] = []
        for stage in _SIMPLIFICATION_STAGES:
            version = SimplificationVersion(
                id=uuid.uuid4(),
                topic_id=data.topic_id,
                stage=stage,
                simplified_content="",  # populated by the Celery worker
                generated_by="celery_worker",
                approval_status=ApprovalStatus.pending,
                is_reusable=False,
                reuse_count=0,
            )
            self.db.add(version)
            stage_versions.append(version)

        await self.db.flush()

        # TODO: enqueue Celery task for LLM-based simplification
        # from app.workers.tasks import run_simplification
        # run_simplification.delay(str(data.topic_id), [str(v.id) for v in stage_versions])

        # Return the stage-1 version as the pipeline entry point
        return stage_versions[0]

    async def approve_version(
        self,
        version_id: uuid.UUID,
        approver_id: uuid.UUID,
        data: ApprovalRequest,
    ) -> SimplificationVersion:
        """
        Approve a pending simplification version.

        Parameters
        ----------
        version_id:
            UUID of the version to approve.
        approver_id:
            UUID of the user performing the approval.
        data:
            Optional notes.

        Returns
        -------
        SimplificationVersion
            The updated version with ``approval_status=approved``.

        Raises
        ------
        VersionNotFoundError
            If the version does not exist.
        VersionAlreadyProcessedError
            If the version is not in ``pending`` status.
        """
        # We need tenant_id for the lookup; since approver_id is a User UUID
        # we accept any tenant here — callers must enforce tenant scope at the
        # API layer. For the DB query we skip the tenant join.
        stmt = (
            select(SimplificationVersion)
            .where(SimplificationVersion.id == version_id)
            .where(SimplificationVersion.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        version = result.scalar_one_or_none()
        if version is None:
            raise VersionNotFoundError(
                f"SimplificationVersion '{version_id}' not found."
            )

        if version.approval_status != ApprovalStatus.pending:
            raise VersionAlreadyProcessedError(
                f"Version '{version_id}' has already been "
                f"{version.approval_status.value}."
            )

        version.approval_status = ApprovalStatus.approved
        version.approved_by = approver_id
        await self.db.flush()
        return version

    async def reject_version(
        self,
        version_id: uuid.UUID,
        approver_id: uuid.UUID,
        data: ApprovalRequest,
    ) -> SimplificationVersion:
        """
        Reject a pending simplification version.

        Parameters
        ----------
        version_id:
            UUID of the version to reject.
        approver_id:
            UUID of the user performing the rejection.
        data:
            Optional notes.

        Returns
        -------
        SimplificationVersion
            The updated version with ``approval_status=rejected``.

        Raises
        ------
        VersionNotFoundError
            If the version does not exist.
        VersionAlreadyProcessedError
            If the version is not in ``pending`` status.
        """
        stmt = (
            select(SimplificationVersion)
            .where(SimplificationVersion.id == version_id)
            .where(SimplificationVersion.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        version = result.scalar_one_or_none()
        if version is None:
            raise VersionNotFoundError(
                f"SimplificationVersion '{version_id}' not found."
            )

        if version.approval_status != ApprovalStatus.pending:
            raise VersionAlreadyProcessedError(
                f"Version '{version_id}' has already been "
                f"{version.approval_status.value}."
            )

        version.approval_status = ApprovalStatus.rejected
        version.approved_by = approver_id
        await self.db.flush()
        return version

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def list_versions(
        self, topic_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> SimplificationListResponse:
        """
        Return all simplification versions for a topic, scoped to the tenant.

        Parameters
        ----------
        topic_id:
            UUID of the topic.
        tenant_id:
            Tenant scope.

        Returns
        -------
        SimplificationListResponse

        Raises
        ------
        VersionNotFoundError
            If the topic does not belong to the tenant.
        """
        from app.models.models import Syllabus  # local import to avoid circular refs

        if not await self._topic_belongs_to_tenant(topic_id, tenant_id):
            raise VersionNotFoundError(
                f"Topic '{topic_id}' not found for this tenant."
            )

        stmt = (
            select(SimplificationVersion)
            .where(SimplificationVersion.topic_id == topic_id)
            .where(SimplificationVersion.deleted_at.is_(None))
            .order_by(SimplificationVersion.stage, SimplificationVersion.created_at.desc())
        )
        result = await self.db.execute(stmt)
        versions = list(result.scalars().all())

        version_reads = [
            SimplificationVersionRead.model_validate(v) for v in versions
        ]
        return SimplificationListResponse(topic_id=topic_id, versions=version_reads)
