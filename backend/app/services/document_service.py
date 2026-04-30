from __future__ import annotations

import json
import os
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.errors import ServiceError
from app.core.config import get_settings
from app.models.document import Document
from app.models.job import ProcessingJob
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import (
    DeleteResponse,
    DocumentResponse,
    ProcessingJobSummary,
    normalize_job_progress_percent,
    resolve_job_progress_message,
)
from app.schemas.settings import redact_sensitive_settings
from app.services.lightrag_service import LightRagService


class DocumentService:
    def __init__(self, db: Session) -> None:
        self.repository = DocumentRepository(db)
        self.settings = get_settings()
        self.lightrag_service = LightRagService()

    def upload(
        self,
        files: list[UploadFile],
        parser: str | None = None,
        document_type_id: str | None = None,
    ) -> list[DocumentResponse]:
        parser_name = parser or self.settings.default_parser
        target_collection = self.settings.default_collection
        documents: list[DocumentResponse] = []

        for upload in files:
            content = upload.file.read()
            filename = upload.filename or "unnamed.bin"
            self._validate_upload(filename, len(content))
            document_id = f"doc-{uuid4().hex[:12]}"
            suffix = Path(filename).suffix.lower() or ".bin"
            storage_path = self.settings.raw_upload_path / f"{document_id}{suffix}"
            storage_path.write_bytes(content)

            document = Document(
                id=document_id,
                name=filename,
                original_filename=filename,
                file_type=suffix.lstrip(".") or "bin",
                collection=target_collection,
                document_type_id=document_type_id,
                storage_path=str(storage_path),
                status="uploaded",
                parser=parser_name,
            )
            saved = self.repository.create_document(document)
            documents.append(DocumentResponse.model_validate(saved, from_attributes=True))

        return documents

    def list_documents(
        self,
        *,
        status: str | None = None,
        name: str | None = None,
        document_type_id: str | None = None,
    ) -> list[DocumentResponse]:
        documents = self.repository.list_documents(status=status, name=name, document_type_id=document_type_id)
        latest_jobs = self.repository.list_latest_jobs([item.id for item in documents])
        visible_documents = [
            item
            for item in documents
            if not self._should_hide_document(item, latest_jobs.get(item.id))
        ]
        return [self._serialize_document(item, latest_jobs.get(item.id)) for item in visible_documents]

    def get_document(self, document_id: str) -> Document:
        try:
            return self.repository.get_document_or_raise(document_id)
        except ValueError as exc:
            raise ServiceError(
                status_code=404,
                code="DOCUMENT_NOT_FOUND",
                message=str(exc),
            ) from exc

    def delete_document(self, document_id: str) -> DeleteResponse:
        try:
            document = self.repository.get_document_or_raise(document_id)
        except ValueError as exc:
            raise ServiceError(
                status_code=404,
                code="DOCUMENT_NOT_FOUND",
                message=str(exc),
            ) from exc
        active_job = self.repository.get_active_job_for_document(document.id)
        if active_job and active_job.status == "processing":
            if active_job.delete_requested:
                return DeleteResponse(
                    document_id=document.id,
                    status=document.status,
                    detail="Delete is already scheduled and will run after the current processing step stops.",
                )
            active_job.cancel_requested = True
            active_job.delete_requested = True
            active_job.error_message = "Deletion requested by administrator."
            active_job.progress_message = "Delete requested. Waiting for the current step to stop."
            self.repository.save_job(active_job)
            return DeleteResponse(
                document_id=document.id,
                status=document.status,
                detail="Delete scheduled. The document will be removed after the current processing step stops.",
            )

        self._purge_document(document)
        return DeleteResponse(
            document_id=document.id,
            status="deleted",
            detail="Document deleted successfully.",
        )

    def _validate_upload(self, filename: str, size_bytes: int) -> None:
        if size_bytes > self.settings.max_upload_size_mb * 1024 * 1024:
            raise ServiceError(
                status_code=400,
                code="DOCUMENT_TOO_LARGE",
                message=f"{filename} exceeds the upload limit.",
            )
        if os.path.basename(filename) != filename:
            raise ServiceError(
                status_code=400,
                code="DOCUMENT_INVALID_FILENAME",
                message="Invalid filename.",
            )

    def _serialize_document(self, document: Document, latest_job: ProcessingJob | None) -> DocumentResponse:
        progress_percent = self._job_progress_percent(latest_job) if latest_job else None
        progress_message = self._job_progress_message(latest_job) if latest_job else None
        doc_type = None
        if document.document_type and document.document_type.deleted_at is None:
            from app.schemas.document import DocumentTypeSummary
            doc_type = DocumentTypeSummary.model_validate(document.document_type, from_attributes=True)
        return DocumentResponse(
            id=document.id,
            name=document.name,
            original_filename=document.original_filename,
            file_type=document.file_type,
            status=document.status,
            current_indexing_type=document.current_indexing_type,
            parser=document.parser,
            document_type_id=document.document_type_id,
            document_type=doc_type,
            created_at=document.created_at,
            updated_at=document.updated_at,
            progress_percent=progress_percent,
            progress_message=progress_message,
            latest_job=self._serialize_job(latest_job) if latest_job else None,
            failure_reason=latest_job.error_message if latest_job and latest_job.error_message else None,
        )

    def _serialize_job(self, job: ProcessingJob) -> ProcessingJobSummary:
        applied_settings = None
        if job.config_json:
            try:
                parsed = json.loads(job.config_json)
                if isinstance(parsed, dict):
                    applied_settings = parsed
            except json.JSONDecodeError:
                applied_settings = None
        return ProcessingJobSummary(
            id=job.id,
            document_id=job.document_id,
            job_type=job.job_type,
            status=job.status,
            progress_percent=self._job_progress_percent(job),
            progress_message=self._job_progress_message(job),
            attempt_count=job.attempt_count,
            cancel_requested=job.cancel_requested,
            delete_requested=job.delete_requested,
            error_message=job.error_message,
            started_at=job.started_at,
            finished_at=job.finished_at,
            created_at=job.created_at,
            applied_settings=redact_sensitive_settings(applied_settings),
        )

    def _purge_document(self, document: Document) -> None:
        self.repository.soft_delete_document(document)
        self.lightrag_service.clear_document_workspace(document.id)
        file_path = Path(document.storage_path)
        if file_path.exists():
            file_path.unlink()

    def _job_progress_percent(self, job: ProcessingJob) -> int:
        return normalize_job_progress_percent(job.status, job.progress_percent)

    def _job_progress_message(self, job: ProcessingJob) -> str | None:
        return resolve_job_progress_message(job.status, job.progress_message)

    def _should_hide_document(self, document: Document, latest_job: ProcessingJob | None) -> bool:
        del document
        if not latest_job:
            return False
        return bool(latest_job.delete_requested and latest_job.status in {"queued", "processing"})
