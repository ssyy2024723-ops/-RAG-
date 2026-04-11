from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    llm_model: Mapped[str] = mapped_column(String(128))
    llm_api_base: Mapped[str] = mapped_column(String(512), default="")
    llm_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_model: Mapped[str] = mapped_column(String(128))
    embedding_api_base: Mapped[str] = mapped_column(String(512), default="")
    embedding_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    rerank_model: Mapped[str] = mapped_column(String(128))
    rerank_api_base: Mapped[str] = mapped_column(String(512), default="")
    rerank_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    parser: Mapped[str] = mapped_column(String(64))
    top_k: Mapped[int] = mapped_column(Integer, default=5)
    retrieval_document_count: Mapped[int] = mapped_column(Integer, default=10)
    top_k_chunks: Mapped[int] = mapped_column(Integer, default=5)
    rerank_top_n: Mapped[int] = mapped_column(Integer, default=20)
    use_rerank: Mapped[bool] = mapped_column(Boolean, default=True)
    include_sources: Mapped[bool] = mapped_column(Boolean, default=True)
    retrieval_mode: Mapped[str] = mapped_column(String(32), default="hybrid")
    lightrag_query_mode: Mapped[str] = mapped_column(String(32), default="hybrid")
    chunk_size: Mapped[int] = mapped_column(Integer, default=1200)
    chunk_overlap: Mapped[int] = mapped_column(Integer, default=120)
    chunk_unit: Mapped[str] = mapped_column(String(32), default="characters")
    embedding_dimension: Mapped[str] = mapped_column(String(32), default="auto")
    processing_timeout_seconds: Mapped[int] = mapped_column(Integer, default=600)
    lightrag_llm_max_async: Mapped[int] = mapped_column(Integer, default=8)
    lightrag_embedding_batch_num: Mapped[int] = mapped_column(Integer, default=64)
    embedding_batch_size: Mapped[int] = mapped_column(Integer, default=64)
    graph_node_limit: Mapped[int] = mapped_column(Integer, default=12)
    graph_focus_depth: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
