from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.auth import User
from app.models.settings import SystemSetting
from app.repositories.settings_repository import SettingsRepository
from app.schemas.chat import ChatRequest
from app.schemas.settings import RuntimeSettingsSnapshot, SettingsResponse, SettingsUpdateRequest


class SettingsService:
    def __init__(self, db: Session) -> None:
        self.repository = SettingsRepository(db)
        self.settings = get_settings()

    def ensure_defaults(self) -> SettingsResponse:
        current = self.repository.get()
        if not current:
            current = self.repository.upsert(
                self._build_setting_record(
                    SettingsResponse(
                        llm_model=self.settings.default_llm_model,
                        llm_api_base=(self.settings.llm_api_base or "").strip(),
                        llm_api_key=(self.settings.llm_api_key or "").strip() or None,
                        embedding_model=self.settings.default_embedding_model,
                        embedding_api_base=self._default_embedding_api_base(),
                        embedding_api_key=self._default_embedding_api_key(),
                        rerank_model=self.settings.default_rerank_model,
                        rerank_api_base=self._default_rerank_api_base(),
                        rerank_api_key=self._default_rerank_api_key(),
                        parser=self.settings.default_parser,
                        retrieval_document_count=10,
                        top_k_chunks=self.settings.default_top_k,
                        rerank_top_n=20,
                        use_rerank=True,
                        include_sources=True,
                        retrieval_mode="hybrid",
                        lightrag_query_mode="hybrid",
                        chunk_size=1200,
                        chunk_overlap=120,
                        chunk_unit="characters",
                        embedding_dimension="auto",
                        processing_timeout_seconds=self.settings.processing_job_timeout_seconds,
                        lightrag_llm_max_async=self.settings.lightrag_llm_max_async,
                        lightrag_embedding_batch_num=self.settings.lightrag_embedding_batch_num,
                        embedding_batch_size=self.settings.embedding_batch_size,
                        graph_node_limit=12,
                        graph_focus_depth=1,
                    )
                )
            )
        elif current.llm_model.strip() == "gpt-4-turbo-preview" and self.settings.default_llm_model.strip():
            current.llm_model = self.settings.default_llm_model
            current = self.repository.save(current)
        current = self._ensure_compatibility(current)
        return SettingsResponse.model_validate(current, from_attributes=True)

    def get(self) -> SettingsResponse:
        return self._build_response_from_record(self.ensure_defaults())

    def get_for_user(self, user: User | None) -> SettingsResponse:
        current = self.get()
        return current if user and user.role == "admin" else current.redacted_copy()

    def update(self, payload: SettingsUpdateRequest) -> SettingsResponse:
        updated = self.repository.upsert(self._build_setting_record(payload))
        return self._build_response_from_record(updated)

    def resolve_chat_settings(self, payload: ChatRequest, *, user: User | None = None) -> RuntimeSettingsSnapshot:
        current = self.get()
        allow_model_overrides = bool(user and user.role == "admin")
        top_k_chunks = payload.top_k_chunks if payload.top_k_chunks is not None else current.top_k_chunks
        rerank_top_n = payload.rerank_top_n if payload.rerank_top_n is not None else current.rerank_top_n
        return RuntimeSettingsSnapshot(
            llm_model=payload.model if allow_model_overrides and payload.model else current.llm_model,
            llm_api_base=current.llm_api_base,
            llm_api_key=current.llm_api_key,
            embedding_model=(
                payload.embedding_model if allow_model_overrides and payload.embedding_model else current.embedding_model
            ),
            embedding_api_base=current.embedding_api_base,
            embedding_api_key=current.embedding_api_key,
            rerank_model=(
                payload.rerank_model if allow_model_overrides and payload.rerank_model else current.rerank_model
            ),
            rerank_api_base=current.rerank_api_base,
            rerank_api_key=current.rerank_api_key,
            parser=payload.parser or current.parser,
            retrieval_document_count=(
                payload.retrieval_document_count
                if payload.retrieval_document_count is not None
                else current.retrieval_document_count
            ),
            top_k_chunks=top_k_chunks,
            rerank_top_n=max(top_k_chunks, rerank_top_n),
            use_rerank=current.use_rerank if payload.use_rerank is None else payload.use_rerank,
            include_sources=current.include_sources if payload.include_sources is None else payload.include_sources,
            retrieval_mode=payload.retrieval_mode or current.retrieval_mode,
            lightrag_query_mode=payload.lightrag_query_mode or current.lightrag_query_mode,
            chunk_size=current.chunk_size,
            chunk_overlap=current.chunk_overlap,
            chunk_unit=current.chunk_unit,
            embedding_dimension=current.embedding_dimension,
            processing_timeout_seconds=current.processing_timeout_seconds,
            lightrag_llm_max_async=current.lightrag_llm_max_async,
            lightrag_embedding_batch_num=current.lightrag_embedding_batch_num,
            embedding_batch_size=current.embedding_batch_size,
            graph_node_limit=payload.graph_node_limit if payload.graph_node_limit is not None else current.graph_node_limit,
            graph_focus_depth=(
                payload.graph_focus_depth if payload.graph_focus_depth is not None else current.graph_focus_depth
            ),
        )

    def _build_setting_record(self, payload: RuntimeSettingsSnapshot) -> SystemSetting:
        return SystemSetting(
            id=1,
            llm_model=payload.llm_model.strip(),
            llm_api_base=(payload.llm_api_base or "").strip(),
            llm_api_key=(payload.llm_api_key or "").strip() or None,
            embedding_model=payload.embedding_model.strip(),
            embedding_api_base=(payload.embedding_api_base or "").strip(),
            embedding_api_key=(payload.embedding_api_key or "").strip() or None,
            rerank_model=payload.rerank_model.strip(),
            rerank_api_base=(payload.rerank_api_base or "").strip(),
            rerank_api_key=(payload.rerank_api_key or "").strip() or None,
            parser=payload.parser.strip(),
            top_k=payload.top_k_chunks,
            retrieval_document_count=payload.retrieval_document_count,
            top_k_chunks=payload.top_k_chunks,
            rerank_top_n=payload.rerank_top_n,
            use_rerank=payload.use_rerank,
            include_sources=payload.include_sources,
            retrieval_mode=payload.retrieval_mode.strip(),
            lightrag_query_mode=payload.lightrag_query_mode.strip(),
            chunk_size=payload.chunk_size,
            chunk_overlap=payload.chunk_overlap,
            chunk_unit=payload.chunk_unit.strip(),
            embedding_dimension=payload.embedding_dimension,
            processing_timeout_seconds=payload.processing_timeout_seconds,
            lightrag_llm_max_async=payload.lightrag_llm_max_async,
            lightrag_embedding_batch_num=payload.lightrag_embedding_batch_num,
            embedding_batch_size=payload.embedding_batch_size,
            graph_node_limit=payload.graph_node_limit,
            graph_focus_depth=payload.graph_focus_depth,
        )

    def _ensure_compatibility(self, current: SystemSetting) -> SystemSetting:
        changed = False
        if getattr(current, "llm_api_base", None) is None:
            current.llm_api_base = (self.settings.llm_api_base or "").strip()
            changed = True
        if not hasattr(current, "llm_api_key"):
            current.llm_api_key = (self.settings.llm_api_key or "").strip() or None
            changed = True
        if getattr(current, "embedding_api_base", None) is None:
            current.embedding_api_base = self._default_embedding_api_base()
            changed = True
        if not hasattr(current, "embedding_api_key"):
            current.embedding_api_key = self._default_embedding_api_key()
            changed = True
        if getattr(current, "rerank_api_base", None) is None:
            current.rerank_api_base = self._default_rerank_api_base()
            changed = True
        if not hasattr(current, "rerank_api_key"):
            current.rerank_api_key = self._default_rerank_api_key()
            changed = True
        if not getattr(current, "retrieval_document_count", None):
            current.retrieval_document_count = 10
            changed = True
        if not getattr(current, "top_k_chunks", None):
            current.top_k_chunks = current.top_k or self.settings.default_top_k
            changed = True
        if not getattr(current, "rerank_top_n", None):
            current.rerank_top_n = max(current.top_k_chunks, 20)
            changed = True
        if not getattr(current, "chunk_size", None):
            current.chunk_size = 1200
            changed = True
        if current.chunk_overlap is None:
            current.chunk_overlap = 120
            changed = True
        if not getattr(current, "chunk_unit", ""):
            current.chunk_unit = "characters"
            changed = True
        if not getattr(current, "embedding_dimension", ""):
            current.embedding_dimension = "auto"
            changed = True
        if not getattr(current, "processing_timeout_seconds", None):
            current.processing_timeout_seconds = self.settings.processing_job_timeout_seconds
            changed = True
        if not getattr(current, "lightrag_llm_max_async", None):
            current.lightrag_llm_max_async = self.settings.lightrag_llm_max_async
            changed = True
        if not getattr(current, "lightrag_embedding_batch_num", None):
            current.lightrag_embedding_batch_num = self.settings.lightrag_embedding_batch_num
            changed = True
        if not getattr(current, "embedding_batch_size", None):
            current.embedding_batch_size = self.settings.embedding_batch_size
            changed = True
        if not getattr(current, "lightrag_query_mode", ""):
            current.lightrag_query_mode = "hybrid"
            changed = True
        if not getattr(current, "graph_node_limit", None):
            current.graph_node_limit = 12
            changed = True
        if not getattr(current, "graph_focus_depth", None):
            current.graph_focus_depth = 1
            changed = True
        if current.rerank_top_n < current.top_k_chunks:
            current.rerank_top_n = current.top_k_chunks
            changed = True
        if current.chunk_overlap >= current.chunk_size:
            current.chunk_overlap = max(current.chunk_size - 1, 0)
            changed = True
        if current.top_k != current.top_k_chunks:
            current.top_k = current.top_k_chunks
            changed = True
        if changed:
            current = self.repository.save(current)
        return current

    def _build_response_from_record(self, setting: SettingsResponse | SystemSetting) -> SettingsResponse:
        current = SettingsResponse.model_validate(setting, from_attributes=True)
        return current.model_copy(
            update={
                "llm_api_base": current.llm_api_base or (self.settings.llm_api_base or "").strip(),
                "llm_api_key": current.llm_api_key or (self.settings.llm_api_key or "").strip() or None,
                "embedding_api_base": current.embedding_api_base or self._default_embedding_api_base(),
                "embedding_api_key": current.embedding_api_key or self._default_embedding_api_key(),
                "rerank_api_base": current.rerank_api_base or self._default_rerank_api_base(),
                "rerank_api_key": current.rerank_api_key or self._default_rerank_api_key(),
            }
        )

    def _default_embedding_api_base(self) -> str:
        provider = (self.settings.embedding_provider or "").strip().lower()
        if provider == "siliconflow":
            return (self.settings.siliconflow_api_base or "").strip()
        return ""

    def _default_embedding_api_key(self) -> str | None:
        provider = (self.settings.embedding_provider or "").strip().lower()
        if provider == "siliconflow":
            return (self.settings.siliconflow_api_key or "").strip() or None
        return None

    def _default_rerank_api_base(self) -> str:
        provider = (self.settings.rerank_provider or "").strip().lower()
        if provider == "siliconflow":
            return (self.settings.siliconflow_api_base or "").strip()
        return ""

    def _default_rerank_api_key(self) -> str | None:
        provider = (self.settings.rerank_provider or "").strip().lower()
        if provider == "siliconflow":
            return (self.settings.siliconflow_api_key or "").strip() or None
        return None
