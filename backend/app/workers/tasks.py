"""
Celery task definitions for the Edumin backend.

Tasks are synchronous entry points that use asyncio.run() to call async
service/engine functions.  Each task is bound (bind=True) so it has access
to self for retry logic.

Tasks:
  - process_uploaded_file  : full curriculum pipeline (parse → extract → map → store)
  - run_evaluation         : AI Feynman evaluation (stub)
  - run_simplification     : LLM content simplification (stub)
"""

import asyncio
import logging
import uuid

from sqlalchemy import select, update

from app.core.database import AsyncSessionLocal
from app.models.models import ContentFile, ProcessingStatus, Syllabus, SyllabusStatus
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _get_session():
    """Return a new AsyncSession (caller is responsible for closing it)."""
    return AsyncSessionLocal()


# ---------------------------------------------------------------------------
# Task 1 — File processing pipeline
# ---------------------------------------------------------------------------


@celery_app.task(bind=True, max_retries=3, queue="curriculum")
def process_uploaded_file(self, file_id: str, tenant_id: str) -> dict:
    """
    Main curriculum ingestion pipeline.

    Steps
    -----
    1. Fetch ContentFile from the database and mark it as *processing*.
    2. Download the raw file bytes from MinIO.
    3. Extract topics via TopicExtractor (stubbed).
    4. Map prerequisites via PrerequisiteMapper (stubbed).
    5. Store topics and embeddings via GraphBuilder (stubbed).
    6. Mark ContentFile as *done*.
    7. Mark the parent Syllabus as *ready*.

    On any unhandled exception the ContentFile is marked *failed* and the
    exception is re-raised so Celery can retry / record the failure.

    Parameters
    ----------
    file_id:
        UUID string of the ContentFile record.
    tenant_id:
        UUID string of the owning Tenant (used for scoped queries).

    Returns
    -------
    dict
        ``{"file_id": ..., "status": "done", "topics_extracted": <int>}``
    """

    async def _run() -> dict:
        async with AsyncSessionLocal() as db:
            try:
                # ----------------------------------------------------------
                # Step 1 — Fetch ContentFile and mark as processing
                # ----------------------------------------------------------
                result = await db.execute(
                    select(ContentFile).where(
                        ContentFile.id == uuid.UUID(file_id),
                        ContentFile.tenant_id == uuid.UUID(tenant_id),
                    )
                )
                content_file = result.scalar_one_or_none()

                if content_file is None:
                    raise ValueError(
                        f"ContentFile {file_id} not found for tenant {tenant_id}"
                    )

                content_file.processing_status = ProcessingStatus.processing
                await db.commit()
                await db.refresh(content_file)

                logger.info(
                    "process_uploaded_file: started file_id=%s tenant_id=%s",
                    file_id,
                    tenant_id,
                )

                # ----------------------------------------------------------
                # Step 2 — Download file from MinIO (stub)
                # ----------------------------------------------------------
                # TODO: integrate MinIO client
                # from app.services.upload_service import download_file
                # raw_bytes = await download_file(content_file.storage_key)
                logger.info(
                    "process_uploaded_file: [stub] downloading storage_key=%s",
                    content_file.storage_key,
                )
                raw_bytes = b""  # placeholder

                # ----------------------------------------------------------
                # Step 3 — Extract topics via TopicExtractor (stub)
                # ----------------------------------------------------------
                # TODO: from app.engines.curriculum.topic_extractor import TopicExtractor
                # extractor = TopicExtractor()
                # topics = await extractor.extract(raw_bytes, content_file.content_type)
                logger.info(
                    "process_uploaded_file: [stub] extracting topics from file_id=%s",
                    file_id,
                )
                topics: list[dict] = []  # placeholder

                # ----------------------------------------------------------
                # Step 4 — Map prerequisites via PrerequisiteMapper (stub)
                # ----------------------------------------------------------
                # TODO: from app.engines.curriculum.prerequisite_mapper import PrerequisiteMapper
                # mapper = PrerequisiteMapper()
                # topics_with_prereqs = await mapper.map(topics)
                logger.info(
                    "process_uploaded_file: [stub] mapping prerequisites for file_id=%s",
                    file_id,
                )
                topics_with_prereqs: list[dict] = topics  # placeholder

                # ----------------------------------------------------------
                # Step 5 — Store topics via GraphBuilder (stub)
                # ----------------------------------------------------------
                # TODO: from app.engines.curriculum.graph_builder import GraphBuilder
                # builder = GraphBuilder(db)
                # await builder.store(content_file.syllabus_id, topics_with_prereqs)
                logger.info(
                    "process_uploaded_file: [stub] storing topics for syllabus_id=%s",
                    content_file.syllabus_id,
                )

                # ----------------------------------------------------------
                # Step 6 — Mark ContentFile as done
                # ----------------------------------------------------------
                content_file.processing_status = ProcessingStatus.done
                await db.commit()

                logger.info(
                    "process_uploaded_file: ContentFile %s marked as done", file_id
                )

                # ----------------------------------------------------------
                # Step 7 — Mark parent Syllabus as ready
                # ----------------------------------------------------------
                await db.execute(
                    update(Syllabus)
                    .where(Syllabus.id == content_file.syllabus_id)
                    .values(status=SyllabusStatus.ready)
                )
                await db.commit()

                logger.info(
                    "process_uploaded_file: Syllabus %s marked as ready",
                    content_file.syllabus_id,
                )

                return {
                    "file_id": file_id,
                    "status": "done",
                    "topics_extracted": len(topics_with_prereqs),
                }

            except Exception as exc:
                # Mark ContentFile as failed before re-raising
                try:
                    await db.execute(
                        update(ContentFile)
                        .where(ContentFile.id == uuid.UUID(file_id))
                        .values(processing_status=ProcessingStatus.failed)
                    )
                    await db.commit()
                except Exception:
                    logger.exception(
                        "process_uploaded_file: failed to update status to 'failed' "
                        "for file_id=%s",
                        file_id,
                    )

                logger.exception(
                    "process_uploaded_file: pipeline failed for file_id=%s", file_id
                )
                raise exc

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc)


# ---------------------------------------------------------------------------
# Task 2 — AI evaluation (stub)
# ---------------------------------------------------------------------------


@celery_app.task(bind=True, max_retries=3, queue="evaluation")
def run_evaluation(self, session_id: str) -> dict:
    """
    Run the Feynman-technique AI evaluation for an EvaluationSession.

    This is a stub implementation.  The full implementation will:
      - Load the EvaluationSession and its Feynman response.
      - Run semantic scoring, LLM assessment, and friction detection.
      - Persist ConfidenceScore and FrictionEvent records.

    Parameters
    ----------
    session_id:
        UUID string of the EvaluationSession to evaluate.

    Returns
    -------
    dict
        ``{"session_id": ..., "status": "completed"}``
    """
    logger.info("run_evaluation: [stub] session_id=%s", session_id)

    # TODO: implement full evaluation pipeline
    # async def _run() -> dict:
    #     async with AsyncSessionLocal() as db:
    #         session = await db.get(EvaluationSession, uuid.UUID(session_id))
    #         evaluator = FeynmanEvaluator()
    #         result = await evaluator.evaluate(session)
    #         ...
    # return asyncio.run(_run())

    return {"session_id": session_id, "status": "completed"}


# ---------------------------------------------------------------------------
# Task 3 — LLM simplification (stub)
# ---------------------------------------------------------------------------


@celery_app.task(bind=True, max_retries=3, queue="adaptation")
def run_simplification(self, topic_id: str, version_ids: list[str]) -> dict:
    """
    Run the LLM-based content simplification pipeline for a topic.

    This is a stub implementation.  The full implementation will:
      - Load the Topic and its existing SimplificationVersions.
      - Run the LangGraph 4-stage simplification pipeline.
      - Persist new SimplificationVersion records.
      - Route for approval if the tenant requires it.

    Parameters
    ----------
    topic_id:
        UUID string of the Topic to simplify.
    version_ids:
        List of UUID strings for existing SimplificationVersion records
        that should be considered as context.

    Returns
    -------
    dict
        ``{"topic_id": ..., "versions_created": <int>, "status": "completed"}``
    """
    logger.info(
        "run_simplification: [stub] topic_id=%s version_ids=%s",
        topic_id,
        version_ids,
    )

    # TODO: implement full simplification pipeline
    # async def _run() -> dict:
    #     async with AsyncSessionLocal() as db:
    #         topic = await db.get(Topic, uuid.UUID(topic_id))
    #         simplifier = Simplifier()
    #         new_versions = await simplifier.run(topic, version_ids)
    #         ...
    # return asyncio.run(_run())

    return {
        "topic_id": topic_id,
        "versions_created": 0,
        "status": "completed",
    }
