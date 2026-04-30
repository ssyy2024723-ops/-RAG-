from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps.auth import require_admin
from app.core.database import get_db
from app.core.errors import ServiceError
from app.core.logging import logger
from app.models.auth import User
from app.schemas.document import (
    DocumentTypeCreate,
    DocumentTypeListResponse,
    DocumentTypeResponse,
    DocumentTypeUpdate,
)
from app.services.document_type_service import DocumentTypeService


router = APIRouter(prefix="/document-types", tags=["document-types"])


@router.get("", response_model=DocumentTypeListResponse)
def list_document_types(
    db: Session = Depends(get_db),
) -> DocumentTypeListResponse:
    try:
        return DocumentTypeListResponse(items=DocumentTypeService(db).list_types())
    except ServiceError:
        raise
    except Exception:
        logger.exception("Unexpected error in list_document_types")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")


@router.post("", response_model=DocumentTypeResponse)
def create_document_type(
    body: DocumentTypeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DocumentTypeResponse:
    try:
        return DocumentTypeService(db).create_type(body)
    except ServiceError:
        raise
    except Exception:
        logger.exception("Unexpected error in create_document_type")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")


@router.put("/{type_id}", response_model=DocumentTypeResponse)
def update_document_type(
    type_id: str,
    body: DocumentTypeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DocumentTypeResponse:
    try:
        return DocumentTypeService(db).update_type(type_id, body)
    except ServiceError:
        raise
    except Exception:
        logger.exception("Unexpected error in update_document_type")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")


@router.delete("/{type_id}", response_model=DocumentTypeResponse)
def delete_document_type(
    type_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> DocumentTypeResponse:
    try:
        return DocumentTypeService(db).delete_type(type_id)
    except ServiceError:
        raise
    except Exception:
        logger.exception("Unexpected error in delete_document_type")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")
