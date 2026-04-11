from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.settings import SystemSetting


class SettingsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self) -> SystemSetting | None:
        return self.db.scalar(select(SystemSetting).where(SystemSetting.id == 1))

    def save(self, setting: SystemSetting) -> SystemSetting:
        self.db.add(setting)
        self.db.commit()
        self.db.refresh(setting)
        return setting

    def upsert(self, setting: SystemSetting) -> SystemSetting:
        existing = self.get()
        if existing:
            existing.llm_model = setting.llm_model
            existing.llm_api_base = setting.llm_api_base
            existing.llm_api_key = setting.llm_api_key
            existing.embedding_model = setting.embedding_model
            existing.embedding_api_base = setting.embedding_api_base
            existing.embedding_api_key = setting.embedding_api_key
            existing.rerank_model = setting.rerank_model
            existing.rerank_api_base = setting.rerank_api_base
            existing.rerank_api_key = setting.rerank_api_key
            existing.parser = setting.parser
            existing.top_k = setting.top_k
            existing.retrieval_document_count = setting.retrieval_document_count
            existing.top_k_chunks = setting.top_k_chunks
            existing.rerank_top_n = setting.rerank_top_n
            existing.use_rerank = setting.use_rerank
            existing.include_sources = setting.include_sources
            existing.retrieval_mode = setting.retrieval_mode
            existing.lightrag_query_mode = setting.lightrag_query_mode
            existing.chunk_size = setting.chunk_size
            existing.chunk_overlap = setting.chunk_overlap
            existing.chunk_unit = setting.chunk_unit
            existing.embedding_dimension = setting.embedding_dimension
            existing.processing_timeout_seconds = setting.processing_timeout_seconds
            existing.lightrag_llm_max_async = setting.lightrag_llm_max_async
            existing.lightrag_embedding_batch_num = setting.lightrag_embedding_batch_num
            existing.embedding_batch_size = setting.embedding_batch_size
            existing.graph_node_limit = setting.graph_node_limit
            existing.graph_focus_depth = setting.graph_focus_depth
            return self.save(existing)

        return self.save(setting)
