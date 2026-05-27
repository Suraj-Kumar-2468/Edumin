"""
Upload service — file upload to MinIO and ContentFile record management.

Files are streamed to MinIO using boto3 (S3-compatible). A ContentFile ORM
record is created with ``processing_status=pending`` so that a downstream
Celery worker can pick it up for parsing and chunking.
"""

from __future__ import annotations

import uuid
from typing import IO

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.models import ContentFile, ProcessingStatus


# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class FileUploadError(Exception):
    """Raised when the file cannot be uploaded to object storage."""


class FileNotFoundError(Exception):
    """Raised when a ContentFile record cannot be found."""


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class UploadService:
    """Handles file uploads to MinIO and ContentFile record lifecycle."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self._s3_client = self._build_s3_client()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_s3_client():  # type: ignore[return]
        """Construct a boto3 S3 client pointed at the configured MinIO endpoint."""
        protocol = "https" if settings.MINIO_USE_SSL else "http"
        endpoint_url = f"{protocol}://{settings.MINIO_ENDPOINT}"
        return boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
        )

    def _build_storage_key(
        self, tenant_id: uuid.UUID, syllabus_id: uuid.UUID, filename: str
    ) -> str:
        """
        Build a deterministic, tenant-scoped object key.

        Pattern: ``<tenant_id>/<syllabus_id>/<file_uuid>/<original_filename>``
        """
        file_uuid = uuid.uuid4()
        return f"{tenant_id}/{syllabus_id}/{file_uuid}/{filename}"

    def _upload_to_minio(
        self, file_obj: IO[bytes], storage_key: str, content_type: str
    ) -> None:
        """
        Upload *file_obj* to MinIO under *storage_key*.

        Raises
        ------
        FileUploadError
            On any boto3 / botocore error.
        """
        try:
            self._s3_client.upload_fileobj(
                file_obj,
                settings.MINIO_BUCKET_NAME,
                storage_key,
                ExtraArgs={"ContentType": content_type},
            )
        except (BotoCoreError, ClientError) as exc:
            raise FileUploadError(
                f"Failed to upload file to object storage: {exc}"
            ) from None

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    async def upload_file(
        self,
        file: UploadFile,
        syllabus_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> ContentFile:
        """
        Upload a file to MinIO and create a pending ContentFile record.

        Parameters
        ----------
        file:
            The ``UploadFile`` instance from FastAPI.
        syllabus_id:
            UUID of the syllabus this file belongs to.
        tenant_id:
            Tenant scope — used for storage key namespacing and the DB record.

        Returns
        -------
        ContentFile
            The newly created ORM instance with ``processing_status=pending``.

        Raises
        ------
        FileUploadError
            If the upload to MinIO fails.
        """
        original_filename = file.filename or "unknown"
        content_type = file.content_type or "application/octet-stream"
        storage_key = self._build_storage_key(tenant_id, syllabus_id, original_filename)

        # Upload to MinIO first; if this fails we do not create a DB record.
        self._upload_to_minio(file.file, storage_key, content_type)

        content_file = ContentFile(
            id=uuid.uuid4(),
            syllabus_id=syllabus_id,
            tenant_id=tenant_id,
            original_filename=original_filename,
            storage_key=storage_key,
            content_type=content_type,
            processing_status=ProcessingStatus.pending,
        )
        self.db.add(content_file)
        await self.db.flush()
        return content_file

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    async def get_file_status(
        self, file_id: uuid.UUID, tenant_id: uuid.UUID
    ) -> ContentFile:
        """
        Retrieve a ContentFile record, scoped to the tenant.

        Parameters
        ----------
        file_id:
            UUID of the ContentFile.
        tenant_id:
            Tenant scope — prevents cross-tenant access.

        Returns
        -------
        ContentFile

        Raises
        ------
        FileNotFoundError
            If no matching record exists.
        """
        stmt = (
            select(ContentFile)
            .where(ContentFile.id == file_id)
            .where(ContentFile.tenant_id == tenant_id)
            .where(ContentFile.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        content_file = result.scalar_one_or_none()
        if content_file is None:
            raise FileNotFoundError(f"ContentFile '{file_id}' not found.")
        return content_file
