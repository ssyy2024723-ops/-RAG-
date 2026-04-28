from __future__ import annotations

import atexit
import asyncio
import hashlib
import json
import logging
import re
import shutil
from collections.abc import Callable
from collections import Counter
from concurrent.futures import Future
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Lock, Thread
from typing import Any

import numpy as np

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.models.document import Document, DocumentChunk
from app.models.kg import KgEntity, KgRelation
from app.schemas.settings import RuntimeSettingsSnapshot
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LlmService
from app.services.rerank_service import RerankService


def _require_lightrag():
    try:
        from lightrag import LightRAG, QueryParam
        from lightrag.utils import wrap_embedding_func_with_attrs
    except Exception as exc:  # pragma: no cover - depends on optional install/runtime
        raise ServiceError(
            status_code=503,
            code="LIGHTRAG_UNAVAILABLE",
            message=f"LightRAG is not available: {exc}",
        ) from exc
    return LightRAG, QueryParam, wrap_embedding_func_with_attrs


RELATION_LABEL_ALIASES = {
    "spouse": "partner",
    "spouse_of": "partner",
    "partner_of": "partner",
    "romantic_partner": "partner",
    "lover": "partner",
    "husband": "partner",
    "wife": "partner",
    "boyfriend": "partner",
    "girlfriend": "partner",
    "family_member": "family",
    "family_of": "family",
    "parent_of": "family",
    "child_of": "family",
    "colleague_of": "colleague",
    "co_worker": "colleague",
    "coworker": "colleague",
    "conflict_with": "conflict",
}
RELATION_DESCRIPTION_FALLBACK_KEYS = {
    "related",
    "relation",
    "relationship",
    "connected",
    "connected_to",
    "associated_with",
    "admiration",
    "affection",
    "closeness",
    "care",
    "acceptance",
    "concern",
}
ROMANTIC_RELATION_PATTERNS = (
    r"\bromantic\b",
    r"\blove\b",
    r"\blover\b",
    r"\bpartner\b",
    r"\bspouse\b",
    r"\bhusband\b",
    r"\bwife\b",
    r"\bboyfriend\b",
    r"\bgirlfriend\b",
    r"\bcommitted romantic relationship\b",
    r"\bliving together\b",
    r"\bsame-sex\b",
    "爱人",
    "恋人",
    "情侣",
    "伴侣",
    "配偶",
    "丈夫",
    "妻子",
    "老公",
    "老婆",
    "相爱",
    "恋爱",
    "同性恋",
    "共同生活",
    "同居",
    "一起生活",
)
FAMILY_RELATION_PATTERNS = (
    r"\bfather and daughter\b",
    r"\bfather and son\b",
    r"\bmother and daughter\b",
    r"\bmother and son\b",
    r"\bsiblings\b",
    r"\bparent and child\b",
    r"\bfather\b",
    r"\bmother\b",
    r"\bdaughter\b",
    r"\bson\b",
    r"\bbrother\b",
    r"\bsister\b",
    "家人",
    "母子",
    "母女",
    "父子",
    "父女",
    "兄弟",
    "姐妹",
    "姐弟",
    "兄妹",
    "父亲",
    "母亲",
    "儿子",
    "女儿",
    "哥哥",
    "姐姐",
    "弟弟",
    "妹妹",
)
COLLEAGUE_RELATION_PATTERNS = (
    r"\bclassmate\b",
    r"\bcolleague\b",
    r"\bcoworker\b",
    r"\bco-worker\b",
    r"\bteacher\b",
    r"\bstudent\b",
    "同学",
    "同事",
    "老师",
    "学生",
    "同桌",
    "室友",
)
CONFLICT_RELATION_PATTERNS = (
    r"\bconflict\b",
    r"\baccus\w*\b",
    r"\bblackmail\b",
    r"\bextortion\b",
    r"\bthreat\w*\b",
    r"\brival\w*\b",
    r"\btension\b",
    "冲突",
    "争执",
    "争吵",
    "威胁",
    "勒索",
    "对立",
    "敌对",
    "矛盾",
)


@dataclass
class LightRagIndexSnapshot:
    chunks: list[DocumentChunk]
    entities: list[KgEntity]
    relations: list[KgRelation]


@dataclass
class LightRagChunkHit:
    chunk_id: str
    document_id: str
    document_name: str
    content: str
    score: float


class _LightRagAsyncLoopRunner:
    def __init__(self) -> None:
        self._lock = Lock()
        self._ready = Event()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: Thread | None = None

    def run(self, coroutine):
        loop = self._ensure_loop()
        future: Future = asyncio.run_coroutine_threadsafe(coroutine, loop)
        return future.result()

    def stop(self) -> None:
        with self._lock:
            loop = self._loop
            thread = self._thread
        if loop and loop.is_running():
            loop.call_soon_threadsafe(loop.stop)
        if thread and thread.is_alive():
            thread.join(timeout=5)

    def _ensure_loop(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop and self._loop.is_running():
                return self._loop
            self._ready = Event()
            self._thread = Thread(target=self._run_loop, name="lightrag-async-loop", daemon=True)
            self._thread.start()
        if not self._ready.wait(timeout=5):
            raise RuntimeError("Timed out starting the LightRAG async event loop.")
        with self._lock:
            if not self._loop:
                raise RuntimeError("LightRAG async event loop failed to start.")
            return self._loop

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        with self._lock:
            self._loop = loop
            self._ready.set()
        try:
            loop.run_forever()
        finally:
            pending = [task for task in asyncio.all_tasks(loop) if not task.done()]
            for task in pending:
                task.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()
            with self._lock:
                if self._loop is loop:
                    self._loop = None
                self._thread = None


_LIGHTRAG_ASYNC_LOOP_RUNNER = _LightRagAsyncLoopRunner()
atexit.register(_LIGHTRAG_ASYNC_LOOP_RUNNER.stop)


@dataclass(frozen=True)
class LightRagProgressUpdate:
    stage: str
    current: int | None = None
    total: int | None = None
    count: int | None = None


LightRagProgressCallback = Callable[[LightRagProgressUpdate], None]
_CHUNK_PROGRESS_PATTERN = re.compile(
    r"Chunk\s+(?P<current>\d+)\s+of\s+(?P<total>\d+)\s+extracted",
    re.IGNORECASE,
)
_MERGING_STAGE_PROGRESS_PATTERN = re.compile(
    r"Merging\s+stage\s+(?P<current>\d+)\s*/\s*(?P<total>\d+)\s*:",
    re.IGNORECASE,
)
_ENTITY_PROGRESS_PATTERN = re.compile(
    r"Phase\s+1:\s+Processing\s+(?P<count>\d+)\s+entities\b",
    re.IGNORECASE,
)
_RELATION_PROGRESS_PATTERN = re.compile(
    r"Phase\s+2:\s+Processing\s+(?P<count>\d+)\s+relations\b",
    re.IGNORECASE,
)
_GRAPH_WRITE_PROGRESS_PATTERN = re.compile(
    r"Phase\s+3:\s+Updating\s+final\b",
    re.IGNORECASE,
)


def _parse_chunk_progress_message(message: str) -> tuple[int, int] | None:
    match = _CHUNK_PROGRESS_PATTERN.search(message or "")
    if not match:
        return None
    current = int(match.group("current"))
    total = int(match.group("total"))
    if total <= 0:
        return None
    return max(0, min(current, total)), total


def _parse_lightrag_progress_message(message: str) -> LightRagProgressUpdate | None:
    chunk_progress = _parse_chunk_progress_message(message)
    if chunk_progress is not None:
        current, total = chunk_progress
        return LightRagProgressUpdate(stage="chunk", current=current, total=total)

    merge_match = _MERGING_STAGE_PROGRESS_PATTERN.search(message or "")
    if merge_match:
        current = int(merge_match.group("current"))
        total = int(merge_match.group("total"))
        if total > 0:
            return LightRagProgressUpdate(
                stage="merge",
                current=max(0, min(current, total)),
                total=total,
            )

    entity_match = _ENTITY_PROGRESS_PATTERN.search(message or "")
    if entity_match:
        return LightRagProgressUpdate(
            stage="entity_merge",
            count=max(int(entity_match.group("count")), 0),
        )

    relation_match = _RELATION_PROGRESS_PATTERN.search(message or "")
    if relation_match:
        return LightRagProgressUpdate(
            stage="relation_merge",
            count=max(int(relation_match.group("count")), 0),
        )

    if _GRAPH_WRITE_PROGRESS_PATTERN.search(message or ""):
        return LightRagProgressUpdate(stage="graph_write")

    return None


class _LightRagProgressHandler(logging.Handler):
    def __init__(self, callback: LightRagProgressCallback) -> None:
        super().__init__(level=logging.INFO)
        self._callback = callback
        self._last_progress: LightRagProgressUpdate | None = None

    def emit(self, record: logging.LogRecord) -> None:
        progress = _parse_lightrag_progress_message(record.getMessage())
        if progress is None or progress == self._last_progress:
            return
        self._last_progress = progress
        try:
            self._callback(progress)
        except Exception:
            # Progress reporting should never interrupt indexing.
            return


class LightRagService:
    _EMBEDDING_DIM_CACHE: dict[str, int] = {}

    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding_service = EmbeddingService()
        self.llm_service = LlmService()
        self.rerank_service = RerankService()

    def workspace_path(self, document_id: str) -> Path:
        return self.settings.storage_root_path / "lightrag" / document_id

    def can_use_real_lightrag(self, effective_settings: RuntimeSettingsSnapshot | None = None) -> bool:
        llm_api_key = (
            (effective_settings.llm_api_key if effective_settings else None)
            or self.settings.llm_api_key
            or ""
        )
        llm_api_base = (
            (effective_settings.llm_api_base if effective_settings else None)
            or self.settings.llm_api_base
            or ""
        )
        if not str(llm_api_key).strip():
            return False
        if not str(llm_api_base).strip():
            return False
        try:
            _require_lightrag()
        except ServiceError:
            return False
        return True

    def clear_document_workspace(self, document_id: str) -> None:
        workspace = self.workspace_path(document_id)
        if workspace.exists():
            shutil.rmtree(workspace)

    def index_document(
        self,
        *,
        document: Document,
        content: str,
        effective_settings: RuntimeSettingsSnapshot,
        progress_callback: LightRagProgressCallback | None = None,
    ) -> LightRagIndexSnapshot:
        self._ensure_real_llm_configured(effective_settings)
        workspace = self.workspace_path(document.id)
        if workspace.exists():
            shutil.rmtree(workspace)
        workspace.mkdir(parents=True, exist_ok=True)

        rag = self._create_rag(document_id=document.id, effective_settings=effective_settings)

        async def _run() -> LightRagIndexSnapshot:
            await rag.initialize_storages()
            try:
                await rag.ainsert(
                    content,
                    ids=document.id,
                    file_paths=document.original_filename or document.name,
                )
                return await self._export_index_snapshot(
                    rag=rag,
                    document=document,
                    effective_settings=effective_settings,
                )
            finally:
                await rag.finalize_storages()

        progress_handler = _LightRagProgressHandler(progress_callback) if progress_callback else None
        lightrag_logger = logging.getLogger("lightrag")
        if progress_handler is not None:
            lightrag_logger.addHandler(progress_handler)
        try:
            try:
                return self._run_async(_run())
            except ServiceError:
                raise
            except Exception as exc:
                raise RuntimeError(f"LightRAG indexing failed: {exc}") from exc
        finally:
            if progress_handler is not None:
                lightrag_logger.removeHandler(progress_handler)
                progress_handler.close()

    def query_documents(
        self,
        *,
        question: str,
        documents: list[Document],
        effective_settings: RuntimeSettingsSnapshot,
        query_mode: str,
    ) -> list[LightRagChunkHit]:
        if not documents:
            return []

        self._ensure_real_llm_configured(effective_settings)

        async def _run() -> list[LightRagChunkHit]:
            hits: list[LightRagChunkHit] = []
            for document in documents:
                workspace = self.workspace_path(document.id)
                if not workspace.exists():
                    raise ServiceError(
                        status_code=409,
                        code="DOCUMENT_REPROCESS_REQUIRED",
                        message=(
                            "Selected LightRAG documents must be reprocessed before chat. "
                            f"Missing workspace for {document.name}."
                        ),
                    )

                try:
                    rag = self._create_rag(document_id=document.id, effective_settings=effective_settings)
                    await rag.initialize_storages()
                    try:
                        query_param = self._build_query_param(
                            effective_settings=effective_settings,
                            query_mode=query_mode,
                        )
                        payload = await rag.aquery_data(question, param=query_param)
                    finally:
                        await rag.finalize_storages()
                except ServiceError:
                    raise
                except Exception as exc:
                    if self._is_embedding_dim_mismatch_error(exc):
                        raise ServiceError(
                            status_code=409,
                            code="DOCUMENT_REPROCESS_REQUIRED",
                            message=(
                                "Selected LightRAG documents must be reprocessed before chat. "
                                f"The stored index for {document.name} uses a different embedding dimension "
                                "than the current embedding model."
                            ),
                        ) from exc
                    raise

                if not isinstance(payload, dict):
                    continue
                data = payload.get("data")
                if not isinstance(data, dict):
                    continue
                raw_chunks = data.get("chunks")
                if not isinstance(raw_chunks, list):
                    continue

                for index, raw_chunk in enumerate(raw_chunks):
                    if not isinstance(raw_chunk, dict):
                        continue
                    raw_chunk_id = str(raw_chunk.get("chunk_id") or "").strip()
                    if not raw_chunk_id:
                        continue
                    hits.append(
                        LightRagChunkHit(
                            chunk_id=self._sql_chunk_id(document.id, raw_chunk_id),
                            document_id=document.id,
                            document_name=document.name,
                            content=str(raw_chunk.get("content") or ""),
                            score=max(0.01, 1.0 - (index * 0.05)),
                        )
                    )
            return hits

        try:
            return self._run_async(_run())
        except ServiceError:
            raise
        except Exception as exc:
            raise RuntimeError(f"LightRAG query failed: {exc}") from exc

    def map_query_mode(self, retrieval_mode: str) -> str:
        normalized = (retrieval_mode or "").strip().lower()
        if normalized in {"local", "global", "hybrid", "naive", "mix", "bypass"}:
            return normalized
        if normalized == "vector":
            return "naive"
        if normalized == "keyword":
            return "local"
        if normalized == "hybrid":
            return "hybrid"
        return "mix"

    def _create_rag(self, *, document_id: str, effective_settings: RuntimeSettingsSnapshot):
        LightRAG, _, wrap_embedding_func_with_attrs = _require_lightrag()
        embedding_dim = self._resolve_embedding_dimension(
            effective_settings.embedding_model,
            api_base=effective_settings.embedding_api_base,
            api_key=effective_settings.embedding_api_key,
        )
        workspace = self.workspace_path(document_id)

        async def llm_model_func(
            prompt: str,
            system_prompt: str | None = None,
            history_messages: list[dict[str, Any]] | None = None,
            **kwargs: Any,
        ) -> str:
            messages: list[dict[str, str]] = []
            if system_prompt:
                messages.append({"role": "system", "content": str(system_prompt)})
            for item in history_messages or []:
                if not isinstance(item, dict):
                    continue
                content = self._message_content(item.get("content"))
                if not content:
                    continue
                role = str(item.get("role") or "user").strip().lower()
                if role not in {"system", "user", "assistant"}:
                    role = "user"
                messages.append({"role": role, "content": content})
            messages.append({"role": "user", "content": str(prompt)})
            return await asyncio.to_thread(
                self.llm_service.complete,
                messages=messages,
                model_name=effective_settings.llm_model,
                temperature=kwargs.get("temperature"),
                max_tokens=kwargs.get("max_tokens"),
                api_base=effective_settings.llm_api_base,
                api_key=effective_settings.llm_api_key,
            )

        @wrap_embedding_func_with_attrs(
            embedding_dim=embedding_dim,
            max_token_size=max(1024, effective_settings.chunk_size * 8),
            model_name=effective_settings.embedding_model,
        )
        async def embedding_func(texts: list[str], **kwargs: Any) -> np.ndarray:
            del kwargs
            vectors = await asyncio.to_thread(
                self.embedding_service.embed_texts,
                list(texts),
                effective_settings.embedding_model,
                effective_settings.embedding_batch_size,
                effective_settings.embedding_api_base,
                effective_settings.embedding_api_key,
            )
            return np.asarray(vectors, dtype=float)

        async def rerank_model_func(
            query: str,
            documents: list[str],
            top_n: int | None = None,
            **kwargs: Any,
        ) -> list[dict[str, Any]]:
            del kwargs
            return await asyncio.to_thread(
                self.rerank_service.rerank,
                query,
                list(documents),
                effective_settings.rerank_model,
                top_n or len(documents),
                api_base=effective_settings.rerank_api_base,
                api_key=effective_settings.rerank_api_key,
            )

        return LightRAG(
            working_dir=str(workspace),
            vector_storage="MilvusVectorDBStorage",
            llm_model_name=effective_settings.llm_model,
            llm_model_func=llm_model_func,
            llm_model_max_async=max(1, effective_settings.lightrag_llm_max_async),
            default_llm_timeout=self.settings.llm_timeout_seconds,
            embedding_func=embedding_func,
            embedding_batch_num=max(
                8,
                min(256, max(effective_settings.lightrag_embedding_batch_num, effective_settings.top_k_chunks * 4)),
            ),
            embedding_func_max_async=2,
            default_embedding_timeout=self.settings.embedding_timeout_seconds,
            rerank_model_func=rerank_model_func if effective_settings.use_rerank else None,
            min_rerank_score=0.0,
            chunk_token_size=max(100, effective_settings.chunk_size),
            chunk_overlap_token_size=min(
                max(effective_settings.chunk_overlap, 0),
                max(effective_settings.chunk_size - 1, 0),
            ),
            top_k=max(effective_settings.retrieval_document_count, 4),
            chunk_top_k=max(
                effective_settings.rerank_top_n if effective_settings.use_rerank else effective_settings.top_k_chunks,
                effective_settings.top_k_chunks,
            ),
            max_graph_nodes=effective_settings.graph_node_limit,
            enable_llm_cache=False,
            enable_llm_cache_for_entity_extract=False,
        )

    def _build_query_param(self, *, effective_settings: RuntimeSettingsSnapshot, query_mode: str):
        _, QueryParam, _ = _require_lightrag()
        return QueryParam(
            mode=query_mode,
            top_k=max(effective_settings.retrieval_document_count, 4),
            chunk_top_k=max(
                effective_settings.rerank_top_n if effective_settings.use_rerank else effective_settings.top_k_chunks,
                effective_settings.top_k_chunks,
            ),
            enable_rerank=effective_settings.use_rerank,
        )

    async def _export_index_snapshot(
        self,
        *,
        rag,
        document: Document,
        effective_settings: RuntimeSettingsSnapshot,
    ) -> LightRagIndexSnapshot:
        status = await rag.doc_status.get_by_id(document.id)
        if not isinstance(status, dict):
            raise RuntimeError("LightRAG did not create document status metadata.")
        if self._normalize_doc_status(status.get("status")) != "processed":
            raise RuntimeError(f"LightRAG did not finish processing the document: {status.get('status')}")

        raw_chunk_ids = [
            str(chunk_id).strip()
            for chunk_id in status.get("chunks_list", [])
            if str(chunk_id).strip()
        ]
        raw_chunks = await rag.text_chunks.get_by_ids(raw_chunk_ids) if raw_chunk_ids else []
        raw_to_sql_chunk_id = {
            raw_chunk_id: self._sql_chunk_id(document.id, raw_chunk_id)
            for raw_chunk_id in raw_chunk_ids
        }

        chunks: list[DocumentChunk] = []
        chunk_lookup: dict[str, DocumentChunk] = {}
        for index, (raw_chunk_id, raw_chunk) in enumerate(zip(raw_chunk_ids, raw_chunks)):
            if not isinstance(raw_chunk, dict):
                continue
            sql_chunk_id = raw_to_sql_chunk_id[raw_chunk_id]
            chunk_index = int(raw_chunk.get("chunk_order_index", index) or index)
            token_count = int(raw_chunk.get("tokens", 0) or 0)
            metadata = {
                "lightrag_chunk_id": raw_chunk_id,
                "file_path": raw_chunk.get("file_path"),
                "full_doc_id": raw_chunk.get("full_doc_id"),
            }
            chunk = DocumentChunk(
                id=sql_chunk_id,
                document_id=document.id,
                chunk_index=chunk_index,
                content=str(raw_chunk.get("content") or ""),
                token_count=token_count,
                page_no=None,
                indexing_type="lightrag",
                metadata_json=json.dumps(metadata, ensure_ascii=False),
                vector_id=raw_chunk_id,
            )
            chunks.append(chunk)
            chunk_lookup[sql_chunk_id] = chunk

        raw_nodes = await rag.chunk_entity_relation_graph.get_all_nodes()
        raw_edges = await rag.chunk_entity_relation_graph.get_all_edges()

        degree_by_name: Counter[str] = Counter()
        for edge in raw_edges:
            if not isinstance(edge, dict):
                continue
            source_name = str(edge.get("source") or "").strip()
            target_name = str(edge.get("target") or "").strip()
            if source_name:
                degree_by_name[source_name] += 1
            if target_name:
                degree_by_name[target_name] += 1

        entities: list[KgEntity] = []
        entity_id_by_name: dict[str, str] = {}
        total_chunks = max(len(chunks), 1)
        for raw_node in raw_nodes:
            if not isinstance(raw_node, dict):
                continue
            entity_name = str(raw_node.get("entity_id") or raw_node.get("id") or "").strip()
            if not entity_name:
                continue
            sql_entity_id = self._stable_id("lent", document.id, entity_name)
            source_chunk_ids = self._map_source_chunk_ids(
                document.id,
                str(raw_node.get("source_id") or ""),
            )
            unique_chunk_ids = list(dict.fromkeys(source_chunk_ids))
            chunk_count = len(unique_chunk_ids)
            mention_count = max(chunk_count, degree_by_name.get(entity_name, 0))
            score = float((chunk_count * 1.5) + degree_by_name.get(entity_name, 0))
            entities.append(
                KgEntity(
                    id=sql_entity_id,
                    document_id=document.id,
                    name=entity_name,
                    entity_type=str(raw_node.get("entity_type") or "Entity"),
                    description=self._clean_text(raw_node.get("description")),
                    aliases_json=json.dumps([], ensure_ascii=False),
                    mention_count=mention_count,
                    chunk_count=chunk_count,
                    chapter_coverage=round(chunk_count / total_chunks, 4),
                    is_primary=False,
                    source_chunk_id=unique_chunk_ids[0] if unique_chunk_ids else None,
                    score=score,
                )
            )
            entity_id_by_name[entity_name] = sql_entity_id

        if entities:
            primary_entity = max(
                entities,
                key=lambda item: (item.score, item.mention_count, item.chunk_count, item.name),
            )
            primary_entity.is_primary = True

        relations: list[KgRelation] = []
        for raw_edge in raw_edges:
            if not isinstance(raw_edge, dict):
                continue
            source_name = str(raw_edge.get("source") or "").strip()
            target_name = str(raw_edge.get("target") or "").strip()
            if source_name not in entity_id_by_name or target_name not in entity_id_by_name:
                continue
            normalized_source, normalized_target = sorted((source_name, target_name))
            relation_id = self._stable_id("lrel", document.id, normalized_source, normalized_target)
            source_chunk_ids = self._map_source_chunk_ids(
                document.id,
                str(raw_edge.get("source_id") or ""),
            )
            unique_chunk_ids = list(dict.fromkeys(source_chunk_ids))
            relation_type = self._relation_label(raw_edge)
            relations.append(
                KgRelation(
                    id=relation_id,
                    document_id=document.id,
                    source_entity_id=entity_id_by_name[source_name],
                    target_entity_id=entity_id_by_name[target_name],
                    relation_type=relation_type,
                    description=self._clean_text(raw_edge.get("description")),
                    evidence_text=self._build_evidence(unique_chunk_ids, chunk_lookup),
                    evidence_count=len(unique_chunk_ids),
                    source_chunk_id=unique_chunk_ids[0] if unique_chunk_ids else None,
                    score=float(raw_edge.get("weight", 0.0) or 0.0),
                )
            )

        return LightRagIndexSnapshot(chunks=chunks, entities=entities, relations=relations)

    def _normalize_doc_status(self, value: Any) -> str:
        raw = getattr(value, "value", value)
        normalized = str(raw or "").strip().lower()
        if normalized.startswith("docstatus."):
            normalized = normalized.split(".", 1)[1]
        return normalized

    def _resolve_embedding_dimension(
        self,
        model_name: str,
        *,
        api_base: str | None = None,
        api_key: str | None = None,
    ) -> int:
        cache_key = "::".join([str(api_base or "").strip(), model_name.strip()])
        cached = self._EMBEDDING_DIM_CACHE.get(cache_key)
        if cached:
            return cached
        vector = self.embedding_service.embed_query(
            "LightRAG dimension probe",
            model_name,
            api_base=api_base,
            api_key=api_key,
        )
        if not vector:
            raise ServiceError(
                status_code=502,
                code="LIGHTRAG_EMBEDDING_FAILED",
                message=f"Failed to resolve embedding dimension for {model_name}.",
            )
        dimension = len(vector)
        self._EMBEDDING_DIM_CACHE[cache_key] = dimension
        return dimension

    def _ensure_real_llm_configured(self, effective_settings: RuntimeSettingsSnapshot | None = None) -> None:
        llm_api_key = (
            (effective_settings.llm_api_key if effective_settings else None)
            or self.settings.llm_api_key
            or ""
        )
        llm_api_base = (
            (effective_settings.llm_api_base if effective_settings else None)
            or self.settings.llm_api_base
            or ""
        )
        if str(llm_api_key).strip() and str(llm_api_base).strip():
            return
        raise ServiceError(
            status_code=503,
            code="LIGHTRAG_LLM_CONFIG_MISSING",
            message=(
                "Real LightRAG requires server-side LLM credentials. "
                "Configure EKG_LLM_API_BASE and EKG_LLM_API_KEY instead of using fake fallback."
            ),
        )

    def _message_content(self, value: Any) -> str:
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            parts = [self._message_content(item) for item in value]
            return "\n".join(part for part in parts if part).strip()
        if isinstance(value, dict):
            if value.get("type") == "text" and isinstance(value.get("text"), str):
                return value["text"]
            if isinstance(value.get("content"), str):
                return value["content"]
        return ""

    def _map_source_chunk_ids(self, document_id: str, source_id: str) -> list[str]:
        raw_chunk_ids = [item.strip() for item in source_id.split("<SEP>") if item and item.strip()]
        return [self._sql_chunk_id(document_id, raw_chunk_id) for raw_chunk_id in raw_chunk_ids]

    def _sql_chunk_id(self, document_id: str, raw_chunk_id: str) -> str:
        return self._stable_id("lchk", document_id, raw_chunk_id)

    def _stable_id(self, prefix: str, *parts: str) -> str:
        digest = hashlib.md5("\x1f".join(parts).encode("utf-8")).hexdigest()[:24]
        return f"{prefix}-{digest}"

    def _relation_label(self, raw_edge: dict[str, Any]) -> str:
        keywords = str(raw_edge.get("keywords") or "").strip()
        description = self._clean_text(raw_edge.get("description")) or ""
        if keywords:
            label = keywords.split(",", 1)[0][:64] or "related"
            return self._normalize_relation_label(label, description)
        if description:
            inferred = self._normalize_relation_label("", description)
            return inferred or description[:64]
        return "related"

    def _normalize_relation_label(self, label: str, description: str) -> str:
        raw_label = str(label or "").strip()
        normalized = re.sub(r"[^a-z0-9]+", "_", raw_label.lower()).strip("_")
        if normalized in RELATION_LABEL_ALIASES:
            return RELATION_LABEL_ALIASES[normalized]
        if normalized in {"partner", "family", "colleague", "conflict"}:
            return normalized
        inferred = self._infer_relation_from_description(description)
        if inferred and (not normalized or normalized in RELATION_DESCRIPTION_FALLBACK_KEYS):
            return inferred
        return raw_label[:64] or inferred or "related"

    def _infer_relation_from_description(self, description: str) -> str | None:
        text = str(description or "").strip().lower()
        if not text:
            return None
        if self._matches_relation_pattern(text, ROMANTIC_RELATION_PATTERNS):
            return "partner"
        if self._matches_relation_pattern(text, FAMILY_RELATION_PATTERNS):
            return "family"
        if self._matches_relation_pattern(text, COLLEAGUE_RELATION_PATTERNS):
            return "colleague"
        if self._matches_relation_pattern(text, CONFLICT_RELATION_PATTERNS):
            return "conflict"
        return None

    def _matches_relation_pattern(self, text: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)

    def _build_evidence(self, chunk_ids: list[str], chunk_lookup: dict[str, DocumentChunk]) -> str | None:
        for chunk_id in chunk_ids:
            chunk = chunk_lookup.get(chunk_id)
            if chunk and chunk.content.strip():
                return chunk.content[:500]
        return None

    def _clean_text(self, value: Any) -> str | None:
        text = str(value or "").strip()
        return text or None

    def _is_embedding_dim_mismatch_error(self, exc: Exception) -> bool:
        message = str(exc or "").strip().lower()
        return "embedding dim mismatch" in message or "different embedding dimension" in message

    def _run_async(self, coroutine):
        return _LIGHTRAG_ASYNC_LOOP_RUNNER.run(coroutine)
