from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.models.document import Document, DocumentChunk
from app.models.job import ProcessingJob
from app.models.kg import KgEntity, KgRelation
from app.services.milvus_service import get_milvus_service


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_document(self, document: Document) -> Document:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def list_documents(
        self,
        *,
        collection: str | None = None,
        status: str | None = None,
        name: str | None = None,
        document_type_id: str | None = None,
    ) -> list[Document]:
        statement = select(Document).where(Document.deleted_at.is_(None))
        if collection:
            statement = statement.where(Document.collection == collection)
        if status:
            statement = statement.where(Document.status == status)
        if name:
            statement = statement.where(Document.name.ilike(f"%{name.strip()}%"))
        if document_type_id:
            statement = statement.where(Document.document_type_id == document_type_id)
        statement = statement.options(joinedload(Document.document_type))
        statement = statement.order_by(Document.updated_at.desc(), Document.created_at.desc(), Document.name.asc())
        return list(self.db.scalars(statement).unique())

    def get_document(self, document_id: str) -> Document | None:
        statement = select(Document).options(joinedload(Document.document_type)).where(Document.id == document_id, Document.deleted_at.is_(None))
        return self.db.scalar(statement)

    def get_document_or_raise(self, document_id: str) -> Document:
        document = self.get_document(document_id)
        if not document:
            raise ValueError("Document not found.")
        return document

    def replace_chunks(self, document_id: str, chunks: list[DocumentChunk]) -> None:
        self.db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
        for chunk in chunks:
            self.db.add(chunk)
        self.db.commit()

    def replace_graph(self, document_id: str, entities: list[KgEntity], relations: list[KgRelation]) -> None:
        self.db.execute(delete(KgRelation).where(KgRelation.document_id == document_id))
        self.db.execute(delete(KgEntity).where(KgEntity.document_id == document_id))
        for entity in entities:
            self.db.add(entity)
        for relation in relations:
            self.db.add(relation)
        self.db.commit()

    def create_job(self, job: ProcessingJob) -> ProcessingJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def save_job(self, job: ProcessingJob) -> ProcessingJob:
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job(self, job_id: str) -> ProcessingJob | None:
        statement = select(ProcessingJob).where(ProcessingJob.id == job_id)
        return self.db.scalar(statement)

    def get_job_or_raise(self, job_id: str) -> ProcessingJob:
        job = self.get_job(job_id)
        if not job:
            raise ValueError("Processing job not found.")
        return job

    def list_jobs_for_document(self, document_id: str) -> list[ProcessingJob]:
        statement = (
            select(ProcessingJob)
            .where(ProcessingJob.document_id == document_id)
            .order_by(ProcessingJob.created_at.desc(), ProcessingJob.id.desc())
        )
        return list(self.db.scalars(statement))

    def get_latest_job_for_document(self, document_id: str) -> ProcessingJob | None:
        statement = (
            select(ProcessingJob)
            .where(ProcessingJob.document_id == document_id)
            .order_by(ProcessingJob.created_at.desc(), ProcessingJob.id.desc())
            .limit(1)
        )
        return self.db.scalar(statement)

    def get_active_job_for_document(self, document_id: str) -> ProcessingJob | None:
        statement = (
            select(ProcessingJob)
            .where(
                ProcessingJob.document_id == document_id,
                ProcessingJob.status.in_(("queued", "processing")),
            )
            .order_by(ProcessingJob.created_at.desc(), ProcessingJob.id.desc())
            .limit(1)
        )
        return self.db.scalar(statement)

    def list_latest_jobs(self, document_ids: list[str]) -> dict[str, ProcessingJob]:
        if not document_ids:
            return {}
        statement = (
            select(ProcessingJob)
            .where(ProcessingJob.document_id.in_(document_ids))
            .order_by(ProcessingJob.document_id.asc(), ProcessingJob.created_at.desc(), ProcessingJob.id.desc())
        )
        jobs = list(self.db.scalars(statement))
        latest: dict[str, ProcessingJob] = {}
        for job in jobs:
            latest.setdefault(job.document_id, job)
        return latest

    def list_incomplete_jobs(self) -> list[ProcessingJob]:
        statement = (
            select(ProcessingJob)
            .where(ProcessingJob.status.in_(("queued", "processing")))
            .order_by(ProcessingJob.created_at.asc(), ProcessingJob.id.asc())
        )
        return list(self.db.scalars(statement))

    def save_document(self, document: Document) -> Document:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def commit(self) -> None:
        self.db.commit()

    def soft_delete_document(self, document: Document) -> None:
        document.deleted_at = datetime.now(timezone.utc)
        document.status = "deleted"
        self.db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        self.db.execute(delete(KgRelation).where(KgRelation.document_id == document.id))
        self.db.execute(delete(KgEntity).where(KgEntity.document_id == document.id))
        self.db.execute(delete(ProcessingJob).where(ProcessingJob.document_id == document.id))
        self.db.commit()
        get_milvus_service().delete_by_document_all(document.id)
