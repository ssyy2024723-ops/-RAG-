from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.api.deps.auth import require_admin
from app.core.database import get_db
from app.models.auth import User
from app.schemas.document import (
    DeleteResponse,
    DocumentListResponse,
    DocumentProcessResponse,
    DocumentResponse,
    ProcessingJobListResponse,
    ProcessingJobSummary,
)
from app.services.document_service import DocumentService
from app.services.processing_service import ProcessingService
from app.workers.processing import get_processing_worker


router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=list[DocumentResponse] | DocumentResponse)
def upload_documents(
    files: list[UploadFile] = File(...),
    indexing_type: str = Form(default="rag"),
    parser: str = Form(default="docling"),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    del indexing_type
    items = DocumentService(db).upload(files=files, parser=parser)
    return items[0] if len(items) == 1 else items


@router.get("", response_model=DocumentListResponse)
def list_documents(
    status: str | None = None,
    name: str | None = None,
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    return DocumentListResponse(items=DocumentService(db).list_documents(status=status, name=name))


@router.post("/{document_id}/process", response_model=DocumentProcessResponse)
def process_document(
    document_id: str,
    indexing_type: str = "rag",
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DocumentProcessResponse:
    document = DocumentService(db).get_document(document_id)
    response = ProcessingService(db).submit_document(document, indexing_type=indexing_type)
    get_processing_worker().enqueue(response.job_id)
    return response


@router.get("/{document_id}/jobs", response_model=ProcessingJobListResponse)
def list_document_jobs(
    document_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ProcessingJobListResponse:
    return ProcessingJobListResponse(items=ProcessingService(db).list_jobs(document_id))


@router.get("/jobs/{job_id}", response_model=ProcessingJobSummary)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ProcessingJobSummary:
    return ProcessingService(db).get_job_status(job_id)


@router.post("/{document_id}/jobs/{job_id}/retry", response_model=DocumentProcessResponse)
def retry_document_job(
    document_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DocumentProcessResponse:
    response = ProcessingService(db).retry_job(document_id, job_id)
    get_processing_worker().enqueue(response.job_id)
    return response


@router.post("/jobs/{job_id}/cancel", response_model=ProcessingJobSummary)
def cancel_document_job(
    job_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ProcessingJobSummary:
    return ProcessingService(db).cancel_job(job_id)


@router.delete("/{document_id}", response_model=DeleteResponse)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DeleteResponse:
    return DocumentService(db).delete_document(document_id)
