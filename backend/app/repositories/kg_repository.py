from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.kg import KgEntity, KgRelation


class KgRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_entity(self, entity_id: str) -> KgEntity | None:
        return self.db.scalar(select(KgEntity).where(KgEntity.id == entity_id))

    def list_entities(
        self,
        *,
        document_id: str | None = None,
        entity_ids: list[str] | None = None,
        limit: int | None = None,
    ) -> list[KgEntity]:
        statement = select(KgEntity)
        if document_id:
            statement = statement.where(KgEntity.document_id == document_id)
        if entity_ids:
            statement = statement.where(KgEntity.id.in_(entity_ids))
        statement = statement.order_by(
            KgEntity.is_primary.desc(),
            KgEntity.score.desc(),
            KgEntity.mention_count.desc(),
            KgEntity.name.asc(),
        )
        if limit is not None:
            statement = statement.limit(limit)
        return list(self.db.scalars(statement))

    def list_entities_by_chunk_ids(self, chunk_ids: list[str]) -> list[KgEntity]:
        if not chunk_ids:
            return []
        statement = (
            select(KgEntity)
            .where(KgEntity.source_chunk_id.in_(chunk_ids))
            .order_by(KgEntity.is_primary.desc(), KgEntity.score.desc(), KgEntity.name.asc())
        )
        return list(self.db.scalars(statement))

    def list_relations(
        self,
        *,
        document_id: str | None = None,
        entity_ids: list[str] | None = None,
        limit: int | None = None,
    ) -> list[KgRelation]:
        statement = select(KgRelation)
        if document_id:
            statement = statement.where(KgRelation.document_id == document_id)
        if entity_ids:
            statement = statement.where(
                or_(
                    KgRelation.source_entity_id.in_(entity_ids),
                    KgRelation.target_entity_id.in_(entity_ids),
                )
            )
        statement = statement.order_by(KgRelation.score.desc(), KgRelation.evidence_count.desc(), KgRelation.id.asc())
        if limit is not None:
            statement = statement.limit(limit)
        return list(self.db.scalars(statement))

    def latest_document_id(self) -> str | None:
        statement = (
            select(KgEntity.document_id)
            .order_by(KgEntity.created_at.desc(), KgEntity.document_id.asc())
            .limit(1)
        )
        return self.db.scalar(statement)
