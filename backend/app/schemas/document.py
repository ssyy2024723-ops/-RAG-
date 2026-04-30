from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


DEFAULT_JOB_PROGRESS_MESSAGES = {
    "queued": "Waiting in processing queue.",
    "processing": "Preparing document processing.",
    "ready": "Processing complete.",
    "failed": "Processing failed.",
    "cancelled": "Processing cancelled.",
}

DEFAULT_JOB_PROGRESS_PERCENT = {
    "queued": 0,
    "processing": 5,
    "ready": 100,
    "failed": 0,
    "cancelled": 0,
}


def normalize_job_progress_percent(status: str, value: int | None) -> int:
    normalized_status = str(status or "").strip().lower()
    resolved = DEFAULT_JOB_PROGRESS_PERCENT.get(normalized_status, 0) if value is None else int(value)
    return max(0, min(100, resolved))


def resolve_job_progress_message(status: str, value: str | None) -> str | None:
    cleaned = str(value or "").strip()
    if cleaned:
        return cleaned
    return DEFAULT_JOB_PROGRESS_MESSAGES.get(str(status or "").strip().lower())


class ProcessingJobSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    job_type: str
    status: str
    progress_percent: int = 0
    progress_message: str | None = None
    attempt_count: int = 1
    cancel_requested: bool = False
    delete_requested: bool = False
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime
    applied_settings: dict[str, Any] | None = None


class DocumentTypeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None = None


class DocumentTypeCreate(BaseModel):
    name: str
    description: str | None = None


class DocumentTypeUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class DocumentTypeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None = None
    created_at: datetime


class DocumentTypeListResponse(BaseModel):
    items: list[DocumentTypeResponse]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    original_filename: str
    file_type: str
    status: str
    current_indexing_type: str | None = None
    parser: str
    document_type_id: str | None = None
    document_type: DocumentTypeSummary | None = None
    created_at: datetime
    updated_at: datetime
    progress_percent: int | None = None
    progress_message: str | None = None
    latest_job: ProcessingJobSummary | None = None
    failure_reason: str | None = None


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]


class DocumentProcessResponse(BaseModel):
    document_id: str
    job_id: str
    status: str
    progress_percent: int = 0
    progress_message: str | None = None
    indexing_type: str
    detail: str
    applied_settings: dict[str, Any] | None = None


class ProcessingJobListResponse(BaseModel):
    items: list[ProcessingJobSummary]


class DeleteResponse(BaseModel):
    document_id: str
    status: str
    detail: str
