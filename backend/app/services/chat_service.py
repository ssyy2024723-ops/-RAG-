from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ServiceError
from app.models.auth import User
from app.models.document import Document, DocumentChunk
from app.schemas.chat import ChatRequest, ChatResponse, SourceItem
from app.schemas.graph import GraphResponse
from app.schemas.settings import RuntimeSettingsSnapshot
from app.services.embedding_service import EmbeddingService
from app.services.graph_enhancement import enhance_runtime_graph
from app.services.kg_service import KgService
from app.services.lightrag_service import LightRagChunkHit, LightRagService
from app.services.llm_service import LlmService
from app.services.milvus_service import get_milvus_service
from app.services.rerank_service import RerankService
from app.services.settings_service import SettingsService


TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9_-]{2,}")
SUPPORTED_CHAT_INDEXING_TYPES = {"rag", "lightrag"}

logger = logging.getLogger(__name__)


@dataclass
class RankedChunk:
    chunk: DocumentChunk
    document_name: str
    score: float


class ChatService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.kg_service = KgService(db)
        self.settings_service = SettingsService(db)
        self.embedding_service = EmbeddingService()
        self.llm_service = LlmService()
        self.lightrag_service = LightRagService()
        self.rerank_service = RerankService()

    def ask(self, payload: ChatRequest, *, user: User | None = None) -> ChatResponse:
        effective_settings = self.settings_service.resolve_chat_settings(payload, user=user)
        documents = self._list_ready_documents(payload.indexing_type)

        if payload.selected_documents:
            selected_ids = set(payload.selected_documents)
            documents = [document for document in documents if document.id in selected_ids]

        if self._should_use_lightrag(payload, effective_settings, documents):
            lightrag_documents = [
                document
                for document in documents
                if (document.current_indexing_type or "").strip().lower() == "lightrag"
            ]
            return self._ask_with_lightrag(payload, effective_settings, lightrag_documents)

        documents = [
            document
            for document in documents
            if (document.current_indexing_type or "").strip().lower() != "lightrag"
        ]

        try:
            query_embedding = self.embedding_service.embed_query(
                payload.question,
                effective_settings.embedding_model,
                api_base=effective_settings.embedding_api_base,
                api_key=effective_settings.embedding_api_key,
            )
        except Exception as exc:
            raise ServiceError(
                status_code=502,
                code="CHAT_EMBEDDING_FAILED",
                message=f"Embedding request failed: {exc}",
            ) from exc

        self._validate_query_embedding_dimension(query_embedding, effective_settings)
        ranked_chunks = self._rank_chunks(
            question=payload.question,
            query_embedding=query_embedding,
            documents=documents,
            effective_settings=effective_settings,
        )

        if effective_settings.use_rerank and len(ranked_chunks) > 1:
            try:
                ranked_chunks = self._rerank_chunks(payload.question, ranked_chunks, effective_settings)
            except Exception as exc:
                raise ServiceError(
                    status_code=502,
                    code="CHAT_RERANK_FAILED",
                    message=f"Rerank request failed: {exc}",
                ) from exc

        if not ranked_chunks:
            return ChatResponse(
                answer="No relevant document chunks were found for this question.",
                applied_settings=effective_settings,
            )

        answer = self._generate_answer(payload, ranked_chunks, effective_settings)
        return self._build_chat_response(
            payload=payload,
            effective_settings=effective_settings,
            ranked_chunks=ranked_chunks,
            answer=answer,
        )

    def _ask_with_llm_only(
        self,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
    ) -> ChatResponse:
        answer = self._generate_plain_answer(payload, effective_settings)
        return ChatResponse(
            answer=answer,
            applied_settings=effective_settings.redacted_copy(),
        )

    def _should_use_lightrag(
        self,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
        documents: list[Document],
    ) -> bool:
        requested_indexing_type = (payload.indexing_type or "").strip().lower()
        if requested_indexing_type == "lightrag":
            return True

        lightrag_documents = [
            document
            for document in documents
            if (document.current_indexing_type or "").strip().lower() == "lightrag"
        ]
        classic_documents = [
            document
            for document in documents
            if (document.current_indexing_type or "").strip().lower() != "lightrag"
        ]
        if effective_settings.retrieval_mode.lower() == "lightrag":
            return bool(lightrag_documents)
        return bool(lightrag_documents) and not classic_documents

    def _ask_with_lightrag(
        self,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
        documents: list[Document],
    ) -> ChatResponse:
        if not documents:
            return ChatResponse(
                answer="No relevant document chunks were found for this question.",
                applied_settings=effective_settings,
            )

        if not self.lightrag_service.can_use_real_lightrag(effective_settings):
            return self._ask_with_legacy_lightrag(payload, effective_settings, documents)

        query_mode = self.lightrag_service.map_query_mode(effective_settings.lightrag_query_mode)
        hits = self.lightrag_service.query_documents(
            question=payload.question,
            documents=documents,
            effective_settings=effective_settings,
            query_mode=query_mode,
        )
        ranked_chunks = self._hydrate_lightrag_chunks(hits)
        if not ranked_chunks:
            return ChatResponse(
                answer="No relevant document chunks were found for this question.",
                applied_settings=effective_settings,
            )

        ranked_chunks = ranked_chunks[: effective_settings.top_k_chunks]
        answer = self._generate_answer(payload, ranked_chunks, effective_settings)
        return self._build_chat_response(
            payload=payload,
            effective_settings=effective_settings,
            ranked_chunks=ranked_chunks,
            answer=answer,
        )

    def _ask_with_legacy_lightrag(
        self,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
        documents: list[Document],
    ) -> ChatResponse:
        try:
            query_embedding = self.embedding_service.embed_query(
                payload.question,
                effective_settings.embedding_model,
                api_base=effective_settings.embedding_api_base,
                api_key=effective_settings.embedding_api_key,
            )
        except Exception as exc:
            raise ServiceError(
                status_code=502,
                code="CHAT_EMBEDDING_FAILED",
                message=f"Embedding request failed: {exc}",
            ) from exc

        self._validate_query_embedding_dimension(query_embedding, effective_settings)
        ranked_chunks = self._rank_chunks(
            question=payload.question,
            query_embedding=query_embedding,
            documents=documents,
            effective_settings=effective_settings,
        )

        if effective_settings.use_rerank and len(ranked_chunks) > 1:
            try:
                ranked_chunks = self._rerank_chunks(payload.question, ranked_chunks, effective_settings)
            except Exception as exc:
                raise ServiceError(
                    status_code=502,
                    code="CHAT_RERANK_FAILED",
                    message=f"Rerank request failed: {exc}",
                ) from exc

        if not ranked_chunks:
            return ChatResponse(
                answer="No relevant document chunks were found for this question.",
                applied_settings=effective_settings,
            )

        answer = self._generate_answer(payload, ranked_chunks, effective_settings)
        return self._build_chat_response(
            payload=payload,
            effective_settings=effective_settings,
            ranked_chunks=ranked_chunks,
            answer=answer,
        )

    def _hydrate_lightrag_chunks(self, hits: list[LightRagChunkHit]) -> list[RankedChunk]:
        if not hits:
            return []

        seen_chunk_ids: set[str] = set()
        ordered_chunk_ids: list[str] = []
        for hit in hits:
            if hit.chunk_id in seen_chunk_ids:
                continue
            seen_chunk_ids.add(hit.chunk_id)
            ordered_chunk_ids.append(hit.chunk_id)

        chunk_rows = list(
            self.db.scalars(
                select(DocumentChunk).where(DocumentChunk.id.in_(ordered_chunk_ids))
            )
        )
        chunk_by_id = {chunk.id: chunk for chunk in chunk_rows}

        ranked_chunks: list[RankedChunk] = []
        for hit in hits:
            chunk = chunk_by_id.get(hit.chunk_id)
            if not chunk:
                continue
            ranked_chunks.append(
                RankedChunk(
                    chunk=chunk,
                    document_name=hit.document_name,
                    score=hit.score,
                )
            )
        return ranked_chunks

    def _build_chat_response(
        self,
        *,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
        ranked_chunks: list[RankedChunk],
        answer: str,
    ) -> ChatResponse:
        sources = self._build_sources(ranked_chunks) if effective_settings.include_sources else []
        focus_document_id = self._select_focus_document_id(ranked_chunks)
        focus_entity = None
        if focus_document_id:
            focus_chunk_ids = [
                item.chunk.id
                for item in ranked_chunks
                if item.chunk.document_id == focus_document_id
            ]
            focus_entity = self.kg_service.identify_focus_entity(
                document_id=focus_document_id,
                question=payload.question,
                answer=answer,
                chunk_ids=focus_chunk_ids,
            )

        retrieval_mode = effective_settings.retrieval_mode.lower()
        graph = None
        if retrieval_mode in {"hybrid", "lightrag"} and focus_document_id:
            graph = self.kg_service.graph(
                document_id=focus_document_id,
                focus_entity_id=focus_entity.id if focus_entity else None,
                hops=effective_settings.graph_focus_depth,
                limit=effective_settings.graph_node_limit,
            )
            graph = self._enhance_runtime_graph(
                graph=graph,
                question=payload.question,
                answer=answer,
                model_name=effective_settings.llm_model,
                llm_api_base=effective_settings.llm_api_base,
                llm_api_key=effective_settings.llm_api_key,
                focus_entity_label=focus_entity.name if focus_entity else None,
            )

        return ChatResponse(
            answer=answer,
            sources=sources,
            graph=graph,
            applied_settings=effective_settings.redacted_copy(),
            focus_entity_id=focus_entity.id if focus_entity else None,
            focus_entity_label=focus_entity.name if focus_entity else None,
            focus_document_id=focus_document_id,
        )

    def _build_sources(self, ranked_chunks: list[RankedChunk]) -> list[SourceItem]:
        return [
            SourceItem(
                id=item.chunk.id,
                document=item.document_name,
                page=item.chunk.page_no,
                chunk=item.chunk.chunk_index,
                score=round(item.score, 4),
                snippet=self._truncate(item.chunk.content, 220),
            )
            for item in ranked_chunks
        ]

    def _enhance_runtime_graph(
        self,
        *,
        graph: GraphResponse,
        question: str,
        answer: str,
        model_name: str,
        llm_api_base: str | None = None,
        llm_api_key: str | None = None,
        focus_entity_label: str | None,
    ) -> GraphResponse:
        return enhance_runtime_graph(
            graph=graph,
            question=question,
            answer=answer,
            model_name=model_name,
            llm_service=self.llm_service,
            llm_api_base=llm_api_base,
            llm_api_key=llm_api_key,
            focus_entity_label=focus_entity_label,
        )

    def _list_ready_documents(self, indexing_type: str | None = None) -> list[Document]:
        normalized_indexing_type = self._normalize_indexing_type(indexing_type)
        statement = (
            select(Document)
            .where(Document.deleted_at.is_(None), Document.status == "ready")
            .order_by(Document.updated_at.desc())
        )
        if normalized_indexing_type:
            statement = statement.where(Document.current_indexing_type == normalized_indexing_type)
        return list(self.db.scalars(statement))

    def _normalize_indexing_type(self, indexing_type: str | None) -> str | None:
        normalized = (indexing_type or "").strip().lower()
        if not normalized:
            return None
        if normalized not in SUPPORTED_CHAT_INDEXING_TYPES:
            raise ServiceError(
                status_code=400,
                code="CHAT_INDEXING_TYPE_INVALID",
                message=f"Unsupported chat indexing type: {indexing_type}",
            )
        return normalized

    def _rank_chunks(
        self,
        question: str,
        query_embedding: list[float],
        documents: list[Document],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> list[RankedChunk]:
        if not documents:
            return []

        document_ids = [document.id for document in documents]
        dim = len(query_embedding) if query_embedding else 0

        milvus = get_milvus_service()
        provider = self.embedding_service.resolve_provider_name(
            api_base=effective_settings.embedding_api_base,
            api_key=effective_settings.embedding_api_key,
        )

        search_top_k = (
            effective_settings.rerank_top_n * 3
            if effective_settings.use_rerank
            else effective_settings.top_k_chunks * 3
        )

        milvus_results: list[tuple[str, float]] = []
        if dim > 0:
            try:
                milvus_results = milvus.search(
                    dim=dim,
                    query_vector=query_embedding,
                    document_ids=document_ids,
                    top_k=search_top_k,
                    embedding_provider=provider,
                    embedding_model=effective_settings.embedding_model,
                )
            except Exception:
                milvus_results = []

        if milvus_results:
            return self._rank_from_milvus_results(
                question=question,
                milvus_results=milvus_results,
                documents=documents,
                effective_settings=effective_settings,
            )

        return self._rank_lexical_fallback(question, documents, effective_settings)

    def _rank_from_milvus_results(
        self,
        question: str,
        milvus_results: list[tuple[str, float]],
        documents: list[Document],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> list[RankedChunk]:
        vector_ids = [vid for vid, _ in milvus_results]
        chunks = list(
            self.db.scalars(
                select(DocumentChunk).where(DocumentChunk.vector_id.in_(vector_ids))
            )
        )
        chunk_by_vector_id = {chunk.vector_id: chunk for chunk in chunks}

        names = {document.id: document.name for document in documents}

        scored: list[RankedChunk] = []
        for vector_id, milvus_score in milvus_results:
            chunk = chunk_by_vector_id.get(vector_id)
            if not chunk:
                continue
            lex_score = self._lexical_score(question, chunk.content)
            final_score = milvus_score * 0.75 + lex_score * 0.25
            scored.append(
                RankedChunk(
                    chunk=chunk,
                    document_name=names.get(chunk.document_id, chunk.document_id),
                    score=final_score,
                )
            )

        candidate_document_ids = self._select_candidate_document_ids(
            scored,
            documents,
            effective_settings.retrieval_document_count,
        )
        if not candidate_document_ids:
            return []

        candidate_set = set(candidate_document_ids)
        candidate_ranked = [item for item in scored if item.chunk.document_id in candidate_set]
        candidate_ranked.sort(key=lambda item: item.score, reverse=True)
        return candidate_ranked[: effective_settings.top_k_chunks]

    def _rank_lexical_fallback(
        self,
        question: str,
        documents: list[Document],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> list[RankedChunk]:
        document_ids = [document.id for document in documents]
        chunks = list(
            self.db.scalars(
                select(DocumentChunk).where(DocumentChunk.document_id.in_(document_ids))
            )
        )
        if not chunks:
            return []

        names = {document.id: document.name for document in documents}
        ranked = [
            RankedChunk(
                chunk=chunk,
                document_name=names.get(chunk.document_id, chunk.document_id),
                score=self._lexical_score(question, chunk.content),
            )
            for chunk in chunks
        ]

        candidate_document_ids = self._select_candidate_document_ids(
            ranked,
            documents,
            effective_settings.retrieval_document_count,
        )
        if not candidate_document_ids:
            return []

        candidate_set = set(candidate_document_ids)
        candidate_ranked = [item for item in ranked if item.chunk.document_id in candidate_set]
        candidate_ranked.sort(key=lambda item: item.score, reverse=True)
        return candidate_ranked[: effective_settings.top_k_chunks]

    def _rerank_chunks(
        self,
        question: str,
        chunks: list[RankedChunk],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> list[RankedChunk]:
        results = self.rerank_service.rerank(
            query=question,
            documents=[item.chunk.content for item in chunks],
            model_name=effective_settings.rerank_model,
            top_n=len(chunks),
            api_base=effective_settings.rerank_api_base,
            api_key=effective_settings.rerank_api_key,
        )
        rerank_by_index = {item["index"]: item for item in results}
        reranked: list[RankedChunk] = []
        for index, chunk in enumerate(chunks):
            rerank_result = rerank_by_index.get(index)
            if rerank_result is None:
                reranked.append(chunk)
                continue
            reranked.append(
                RankedChunk(
                    chunk=chunk.chunk,
                    document_name=chunk.document_name,
                    score=float(rerank_result["relevance_score"]),
                )
            )
        reranked.sort(key=lambda item: item.score, reverse=True)
        return reranked[: effective_settings.top_k_chunks]

    def _generate_answer(
        self,
        payload: ChatRequest,
        chunks: list[RankedChunk],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an enterprise knowledge assistant. "
                    "Answer the user only with information grounded in the provided context. "
                    "If the context is insufficient, say what is missing instead of making up facts. "
                    "Reply in the same language as the user's question."
                ),
            },
            {
                "role": "user",
                "content": self._build_rag_prompt(payload.question, chunks),
            },
        ]
        return self.llm_service.complete(
            messages=messages,
            model_name=effective_settings.llm_model,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
            api_base=effective_settings.llm_api_base,
            api_key=effective_settings.llm_api_key,
        )

    def _generate_plain_answer(
        self,
        payload: ChatRequest,
        effective_settings: RuntimeSettingsSnapshot,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an enterprise knowledge assistant. "
                    "Respond helpfully and directly. "
                    "Reply in the same language as the user's question."
                ),
            },
            {
                "role": "user",
                "content": payload.question.strip(),
            },
        ]
        return self.llm_service.complete(
            messages=messages,
            model_name=effective_settings.llm_model,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
            api_base=effective_settings.llm_api_base,
            api_key=effective_settings.llm_api_key,
        )

    def _build_rag_prompt(self, question: str, chunks: list[RankedChunk]) -> str:
        lines = [
            "Question:",
            question.strip(),
            "",
            "Retrieved context:",
        ]
        for index, item in enumerate(chunks, start=1):
            page = item.chunk.page_no if item.chunk.page_no is not None else "unknown"
            lines.extend(
                [
                    f"[{index}] Document: {item.document_name}",
                    f"[{index}] Page: {page}; Chunk: {item.chunk.chunk_index}; Score: {round(item.score, 4)}",
                    item.chunk.content.strip(),
                    "",
                ]
            )
        lines.extend(
            [
                "Instructions:",
                "1. Answer the question using the retrieved context.",
                "2. If the context is insufficient, state that clearly.",
                "3. Keep the answer concise and factual.",
            ]
        )
        return "\n".join(lines)

    def _select_focus_document_id(self, chunks: list[RankedChunk]) -> str | None:
        if not chunks:
            return None

        document_scores: dict[str, dict[str, float | int]] = {}
        for index, item in enumerate(chunks):
            stats = document_scores.setdefault(
                item.chunk.document_id,
                {
                    "best_score": item.score,
                    "chunk_count": 0,
                    "first_index": index,
                },
            )
            stats["best_score"] = max(float(stats["best_score"]), item.score)
            stats["chunk_count"] = int(stats["chunk_count"]) + 1

        ranked_documents = sorted(
            document_scores.items(),
            key=lambda entry: (
                -float(entry[1]["best_score"]),
                -int(entry[1]["chunk_count"]),
                int(entry[1]["first_index"]),
                entry[0],
            ),
        )
        return ranked_documents[0][0] if ranked_documents else None

    def _lexical_score(self, question: str, content: str) -> float:
        question_terms = {term.lower() for term in TOKEN_PATTERN.findall(question)}
        if not question_terms:
            return 0.0
        content_terms = {term.lower() for term in TOKEN_PATTERN.findall(content)}
        return len(question_terms & content_terms) / len(question_terms)

    def _truncate(self, value: str, limit: int) -> str:
        clean = " ".join(value.split())
        return clean if len(clean) <= limit else f"{clean[:limit].rstrip()}..."

    def _select_candidate_document_ids(
        self,
        ranked_chunks: list[RankedChunk],
        documents: list[Document],
        retrieval_document_count: int,
    ) -> list[str]:
        if not documents:
            return []

        capped_limit = min(max(retrieval_document_count, 1), len(documents))
        document_order = {document.id: index for index, document in enumerate(documents)}
        document_scores: dict[str, float] = {}
        for item in ranked_chunks:
            score = document_scores.get(item.chunk.document_id)
            if score is None or item.score > score:
                document_scores[item.chunk.document_id] = item.score

        if any(score > 0 for score in document_scores.values()):
            ranked_document_ids = [
                document_id
                for document_id, _ in sorted(
                    document_scores.items(),
                    key=lambda item: (-item[1], document_order.get(item[0], len(documents))),
                )
            ]
            return ranked_document_ids[:capped_limit]

        return [document.id for document in documents[:capped_limit]]

    def _validate_query_embedding_dimension(
        self,
        query_embedding: list[float],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> None:
        configured_dimension = effective_settings.configured_embedding_dimension()
        if configured_dimension is None:
            return
        actual_dimension = len(query_embedding)
        if actual_dimension == configured_dimension:
            return
        raise ServiceError(
            status_code=409,
            code="EMBEDDING_DIMENSION_MISMATCH",
            message=(
                f"Current embedding_dimension is configured as {configured_dimension}d, "
                f"but embedding model '{effective_settings.embedding_model}' returned {actual_dimension}d for the query. "
                "Please switch embedding_dimension back to 'auto' or choose a compatible model."
            ),
        )
