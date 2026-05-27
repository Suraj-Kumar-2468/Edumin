"""
Evaluation service — session lifecycle and result retrieval.

``submit_evaluation`` is intentionally a stub: it persists the Feynman
response and interaction signals, sets the session status to ``in_progress``,
and is designed to hand off to a Celery task for actual AI scoring. The
``get_results`` method returns whatever scoring data has been computed so far.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.models import (
    ConfidenceScore,
    EvaluationSession,
    FrictionEvent,
    SessionStatus,
    Topic,
)
from app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResultResponse,
    SessionCreate,
    SessionRead,
    ConfidenceScoreRead,
    FrictionEventRead,
)


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class SessionNotFoundError(Exception):
    """Raised when an evaluation session cannot be found."""


class SessionAlreadyCompletedError(Exception):
    """Raised when an operation is attempted on an already-completed session."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class EvaluationService:
    """Handles evaluation session creation, submission, and result retrieval."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    async def _get_session(
        self, session_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> EvaluationSession:
        """
        Fetch a session, verifying it belongs to the tenant via its topic's syllabus.

        Raises
        ------
        SessionNotFoundError
        """
        from app.models.models import Syllabus  # local import to avoid circular refs

        stmt = (
            select(EvaluationSession)
            .join(Topic, EvaluationSession.topic_id == Topic.id)
            .join(Syllabus, Topic.syllabus_id == Syllabus.id)
            .where(EvaluationSession.id == session_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(EvaluationSession.deleted_at.is_(None))
            .options(
                selectinload(EvaluationSession.confidence_scores),
                selectinload(EvaluationSession.friction_events),
            )
        )
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        if session is None:
            raise SessionNotFoundError(f"Session '{session_id}' not found.")
        return session

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def create_session(
        self, data: SessionCreate, tenant_id: uuid.UUID
    ) -> EvaluationSession:
        """
        Open a new evaluation session for a student on a topic.

        The topic is verified to belong to the tenant before the session is
        created.

        Parameters
        ----------
        data:
            Validated ``SessionCreate`` payload.
        tenant_id:
            Tenant scope.

        Returns
        -------
        EvaluationSession
            Newly created session with ``status=pending``.

        Raises
        ------
        SessionNotFoundError
            (via topic lookup) if the topic does not belong to the tenant.
        """
        from app.models.models import Syllabus  # local import to avoid circular refs

        # Verify the topic belongs to this tenant
        topic_stmt = (
            select(Topic)
            .join(Syllabus, Topic.syllabus_id == Syllabus.id)
            .where(Topic.id == data.topic_id)
            .where(Syllabus.tenant_id == tenant_id)
            .where(Topic.deleted_at.is_(None))
        )
        topic_result = await self.db.execute(topic_stmt)
        if topic_result.scalar_one_or_none() is None:
            raise SessionNotFoundError(
                f"Topic '{data.topic_id}' not found for this tenant."
            )

        session = EvaluationSession(
            id=uuid.uuid4(),
            student_id=data.student_id,
            topic_id=data.topic_id,
            status=SessionStatus.pending,
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def submit_evaluation(
        self,
        session_id: uuid.UUID,
        data: EvaluationRequest,
        tenant_id: uuid.UUID,
    ) -> EvaluationResultResponse:
        """
        Persist the Feynman response and interaction signals, then queue scoring.

        This is a **stub** — actual AI evaluation is triggered asynchronously
        via a Celery task (not yet wired). The session status is set to
        ``in_progress`` and a placeholder ``EvaluationResultResponse`` is
        returned.

        Parameters
        ----------
        session_id:
            UUID of the session to update.
        data:
            Validated ``EvaluationRequest`` payload.
        tenant_id:
            Tenant scope.

        Returns
        -------
        EvaluationResultResponse
            Contains the updated session; confidence_score and friction_events
            will be populated once the Celery task completes.

        Raises
        ------
        SessionNotFoundError
            If the session does not exist or does not belong to the tenant.
        SessionAlreadyCompletedError
            If the session has already been completed.
        """
        session = await self._get_session(session_id, tenant_id)

        if session.status == SessionStatus.completed:
            raise SessionAlreadyCompletedError(
                f"Session '{session_id}' is already completed."
            )

        # Persist the submitted data
        session.feynman_response = data.feynman_response
        session.interaction_signals = data.interaction_signals.model_dump()
        session.status = SessionStatus.in_progress
        await self.db.flush()

        # TODO: enqueue Celery task for AI scoring
        # from app.workers.tasks import run_evaluation
        # run_evaluation.delay(str(session_id))

        # Build a stub response — scores will be filled in by the worker
        session_read = SessionRead.model_validate(session)

        # Return whatever scores exist (likely none at this point)
        return await self._build_result_response(session, session_read)

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def get_results(
        self, session_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> EvaluationResultResponse:
        """
        Return the current evaluation results for a session.

        Parameters
        ----------
        session_id:
            UUID of the session.
        tenant_id:
            Tenant scope.

        Returns
        -------
        EvaluationResultResponse

        Raises
        ------
        SessionNotFoundError
            If the session does not exist or does not belong to the tenant.
        """
        session = await self._get_session(session_id, tenant_id)
        session_read = SessionRead.model_validate(session)
        return await self._build_result_response(session, session_read)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _build_result_response(
        self,
        session: EvaluationSession,
        session_read: SessionRead,
    ) -> EvaluationResultResponse:
        """
        Assemble an ``EvaluationResultResponse`` from ORM objects.

        Fetches the latest ConfidenceScore and all FrictionEvents for the
        session. If no score exists yet (e.g. worker hasn't run), a zeroed
        placeholder is constructed.
        """
        # Fetch latest confidence score
        score_stmt = (
            select(ConfidenceScore)
            .where(ConfidenceScore.session_id == session.id)
            .order_by(ConfidenceScore.created_at.desc())
            .limit(1)
        )
        score_result = await self.db.execute(score_stmt)
        confidence_score_orm = score_result.scalar_one_or_none()

        # Fetch friction events
        friction_stmt = (
            select(FrictionEvent)
            .where(FrictionEvent.session_id == session.id)
            .order_by(FrictionEvent.created_at)
        )
        friction_result = await self.db.execute(friction_stmt)
        friction_events_orm = list(friction_result.scalars().all())

        if confidence_score_orm is not None:
            confidence_score_read = ConfidenceScoreRead.model_validate(
                confidence_score_orm
            )
        else:
            # Placeholder until the worker populates the score
            confidence_score_read = ConfidenceScoreRead(
                id=uuid.uuid4(),
                session_id=session.id,
                topic_id=session.topic_id,
                student_id=session.student_id,
                semantic_score=0.0,
                test_score=0.0,
                consistency_score=0.0,
                friction_score=0.0,
                composite_score=0.0,
                reasoning="Evaluation pending.",
                created_at=session.created_at,
            )

        friction_events_read = [
            FrictionEventRead.model_validate(fe) for fe in friction_events_orm
        ]

        return EvaluationResultResponse(
            session=session_read,
            confidence_score=confidence_score_read,
            friction_events=friction_events_read,
        )
