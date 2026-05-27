"""
File upload endpoints.

Routes:
  POST /upload/                    — Upload a curriculum file
  GET  /upload/{file_id}/status    — Poll the processing status of an uploaded file
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.models import ContentFile
from app.services.upload_service import (
    FileNotFoundError,
    FileUploadError,
    UploadService,
)
from app.workers.tasks import process_uploaded_file

router = APIRouter()


# ---------------------------------------------------------------------------
# POST /
# ---------------------------------------------------------------------------


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Upload a curriculum file for processing",
)
async def upload_file(
    file: UploadFile,
    syllabus_id: uuid.UUID = Query(..., description="Syllabus this file belongs to"),
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict:
    """
    Upload a file to object storage and create a pending ContentFile record.

    After a successful upload a Celery task is queued to parse the file and
    extract curriculum topics.
    """
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = UploadService(db)
    try:
        content_file: ContentFile = await service.upload_file(
            file=file,
            syllabus_id=syllabus_id,
            tenant_id=tenant_id,
        )
    except FileUploadError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )

    # Queue the processing pipeline
    process_uploaded_file.delay(str(content_file.id), str(tenant_id))

    return {
        "id": str(content_file.id),
        "syllabus_id": str(content_file.syllabus_id),
        "tenant_id": str(content_file.tenant_id),
        "original_filename": content_file.original_filename,
        "content_type": content_file.content_type,
        "processing_status": content_file.processing_status.value,
    }


# ---------------------------------------------------------------------------
# GET /{file_id}/status
# ---------------------------------------------------------------------------


@router.get(
    "/{file_id}/status",
    summary="Get the processing status of an uploaded file",
)
async def get_file_status(
    file_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict:
    """Return the current processing status of the specified ContentFile."""
    tenant_id = uuid.UUID(current_user["tenant_id"])
    service = UploadService(db)
    try:
        content_file: ContentFile = await service.get_file_status(file_id, tenant_id)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    return {
        "id": str(content_file.id),
        "original_filename": content_file.original_filename,
        "processing_status": content_file.processing_status.value,
    }
