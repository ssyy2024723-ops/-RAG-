from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.errors import ServiceError
from app.models.document import DocumentType
from app.schemas.document import DocumentTypeCreate, DocumentTypeResponse, DocumentTypeUpdate


class DocumentTypeService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_types(self) -> list[DocumentTypeResponse]:
        types = (
            self.db.query(DocumentType)
            .where(DocumentType.deleted_at.is_(None))
            .order_by(DocumentType.name.asc())
            .all()
        )
        return [DocumentTypeResponse.model_validate(t, from_attributes=True) for t in types]

    def create_type(self, body: DocumentTypeCreate) -> DocumentTypeResponse:
        name = body.name.strip()
        if not name:
            raise ServiceError(status_code=400, code="DOCUMENT_TYPE_EMPTY_NAME", message="Document type name cannot be empty.")
        existing = self.db.query(DocumentType).where(DocumentType.name == name, DocumentType.deleted_at.is_(None)).first()
        if existing:
            raise ServiceError(status_code=409, code="DOCUMENT_TYPE_DUPLICATE", message=f"Document type '{name}' already exists.")
        dt = DocumentType(
            id=f"dt-{uuid4().hex[:12]}",
            name=name,
            description=body.description.strip() if body.description else None,
        )
        self.db.add(dt)
        self.db.commit()
        self.db.refresh(dt)
        return DocumentTypeResponse.model_validate(dt, from_attributes=True)

    def update_type(self, type_id: str, body: DocumentTypeUpdate) -> DocumentTypeResponse:
        dt = self._get_or_raise(type_id)
        if body.name is not None:
            name = body.name.strip()
            if not name:
                raise ServiceError(status_code=400, code="DOCUMENT_TYPE_EMPTY_NAME", message="Document type name cannot be empty.")
            conflict = (
                self.db.query(DocumentType)
                .where(DocumentType.name == name, DocumentType.id != type_id, DocumentType.deleted_at.is_(None))
                .first()
            )
            if conflict:
                raise ServiceError(status_code=409, code="DOCUMENT_TYPE_DUPLICATE", message=f"Document type '{name}' already exists.")
            dt.name = name
        if body.description is not None:
            dt.description = body.description.strip() or None
        self.db.commit()
        self.db.refresh(dt)
        return DocumentTypeResponse.model_validate(dt, from_attributes=True)

    def delete_type(self, type_id: str) -> DocumentTypeResponse:
        dt = self._get_or_raise(type_id)
        dt.deleted_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(dt)
        return DocumentTypeResponse.model_validate(dt, from_attributes=True)

    def _get_or_raise(self, type_id: str) -> DocumentType:
        dt = self.db.query(DocumentType).where(DocumentType.id == type_id, DocumentType.deleted_at.is_(None)).first()
        if not dt:
            raise ServiceError(status_code=404, code="DOCUMENT_TYPE_NOT_FOUND", message="Document type not found.")
        return dt
