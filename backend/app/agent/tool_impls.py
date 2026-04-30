from __future__ import annotations

import json
import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentChunk
from app.schemas.graph import GraphResponse
from app.schemas.settings import RuntimeSettingsSnapshot
from app.services.embedding_service import EmbeddingService
from app.services.kg_service import KgService
from app.services.lightrag_service import LightRagService
from app.services.milvus_service import get_milvus_service
from app.services.rerank_service import RerankService
from app.services.settings_service import SettingsService

logger = logging.getLogger(__name__)

TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9_-]{2,}")


class ToolImplementations:
    def __init__(self, db: Session, effective_settings: RuntimeSettingsSnapshot, documents: list[Document]) -> None:
        self.db = db
        self.effective_settings = effective_settings
        self.documents = documents
        self._settings_service = SettingsService(db)
        self._embedding_service = EmbeddingService()
        self._rerank_service = RerankService()
        self._rag_documents = [d for d in documents if (d.current_indexing_type or "").strip().lower() != "lightrag"]
        self._lightrag_documents = [d for d in documents if (d.current_indexing_type or "").strip().lower() == "lightrag"]

    def search_knowledge_base(self, query: str, top_k: int) -> str:
        if not self._rag_documents:
            if self._lightrag_documents:
                return json.dumps({"text": "This document uses LightRAG indexing. Try search_lightrag instead.", "sources": []})
            return json.dumps({"text": "No documents are currently available in the knowledge base.", "sources": []})

        return self._search_rag(query, top_k)

    def search_lightrag(self, query: str, top_k: int) -> str:
        if not self._lightrag_documents:
            return json.dumps({"text": "No LightRAG documents available. Try search_knowledge_base instead.", "sources": []})

        lightrag_service = LightRagService()
        if not lightrag_service.can_use_real_lightrag(self.effective_settings):
            return json.dumps({"text": "LightRAG service is not available. Try search_knowledge_base instead.", "sources": []})

        query_mode = lightrag_service.map_query_mode(self.effective_settings.lightrag_query_mode)
        try:
            hits = lightrag_service.query_documents(
                question=query,
                documents=self._lightrag_documents,
                effective_settings=self.effective_settings,
                query_mode=query_mode,
            )
        except Exception as exc:
            logger.warning("LightRAG query failed: %s", exc)
            return json.dumps({"text": f"LightRAG search failed: {exc}", "sources": []})

        if not hits:
            return json.dumps({"text": f"No results found for '{query}' in LightRAG documents.", "sources": []})

        sources = []
        for i, hit in enumerate(hits[:top_k]):
            sources.append({
                "id": hit.chunk_id,
                "document": hit.document_name,
                "page": None,
                "chunk": i,
                "score": round(hit.score, 4),
                "snippet": " ".join((hit.content or "").split())[:220],
            })

        focus_document_id = hits[0].document_id if hits else None
        text = self._format_search_text(query, sources)
        return json.dumps({"text": text, "sources": sources, "focus_document_id": focus_document_id})

    def _search_rag(self, query: str, top_k: int) -> str:
        if not self._rag_documents:
            return json.dumps({"text": "No documents are currently available in the knowledge base.", "sources": []})

        milvus = get_milvus_service()

        try:
            query_embedding = self._embedding_service.embed_query(
                query,
                self.effective_settings.embedding_model,
                api_base=self.effective_settings.embedding_api_base,
                api_key=self.effective_settings.embedding_api_key,
            )
        except Exception as exc:
            logger.warning("Embedding failed for agent search: %s", exc)
            return self._lexical_search_response(query, top_k)

        configured_dim = self.effective_settings.configured_embedding_dimension()
        if configured_dim is not None and len(query_embedding) != configured_dim:
            logger.warning(
                "Embedding dimension mismatch: configured=%d, actual=%d. Falling back to lexical.",
                configured_dim,
                len(query_embedding),
            )
            return self._lexical_search_response(query, top_k)

        dim = len(query_embedding)
        provider = self._embedding_service.resolve_provider_name(
            api_base=self.effective_settings.embedding_api_base,
            api_key=self.effective_settings.embedding_api_key,
        )

        search_top_k = self.effective_settings.rerank_top_n * 3 if self.effective_settings.use_rerank else top_k * 3
        document_ids = [d.id for d in self._rag_documents]

        milvus_results: list[tuple[str, float]] = []
        if dim > 0:
            try:
                milvus_results = milvus.search(
                    dim=dim,
                    query_vector=query_embedding,
                    document_ids=document_ids,
                    top_k=search_top_k,
                    embedding_provider=provider,
                    embedding_model=self.effective_settings.embedding_model,
                )
            except Exception:
                milvus_results = []

        if not milvus_results:
            return self._lexical_search_response(query, top_k)

        return self._milvus_search_response(query, milvus_results, top_k)

    def _milvus_search_response(self, query: str, milvus_results: list[tuple[str, float]], top_k: int) -> str:
        vector_ids = [vid for vid, _ in milvus_results]
        chunks = list(
            self.db.scalars(
                select(DocumentChunk).where(DocumentChunk.vector_id.in_(vector_ids))
            )
        )
        chunk_by_vector_id = {chunk.vector_id: chunk for chunk in chunks}

        document_names = {d.id: d.name for d in self._rag_documents}
        scored: list[tuple[DocumentChunk, str, float]] = []
        for vector_id, milvus_score in milvus_results:
            chunk = chunk_by_vector_id.get(vector_id)
            if not chunk:
                continue
            lex_score = self._lexical_score(query, chunk.content)
            final_score = milvus_score * 0.75 + lex_score * 0.25
            scored.append((chunk, document_names.get(chunk.document_id, chunk.document_id), final_score))

        scored.sort(key=lambda x: x[2], reverse=True)

        if self.effective_settings.use_rerank and len(scored) > 1:
            try:
                rerank_results = self._rerank_service.rerank(
                    query=query,
                    documents=[chunk.content for chunk, _, _ in scored],
                    model_name=self.effective_settings.rerank_model,
                    top_n=len(scored),
                    api_base=self.effective_settings.rerank_api_base,
                    api_key=self.effective_settings.rerank_api_key,
                )
                rerank_map = {item["index"]: item["relevance_score"] for item in rerank_results}
                scored = [
                    (chunk, name, float(rerank_map.get(i, score)))
                    for i, (chunk, name, score) in enumerate(scored)
                ]
                scored.sort(key=lambda x: x[2], reverse=True)
            except Exception as exc:
                logger.warning("Rerank failed for agent search: %s", exc)

        top_chunks = scored[:top_k]
        sources = [
            {
                "id": chunk.id,
                "document": name,
                "page": chunk.page_no,
                "chunk": chunk.chunk_index,
                "score": round(score, 4),
                "snippet": " ".join((chunk.content or "").split())[:220],
            }
            for chunk, name, score in top_chunks
        ]

        focus_document_id = self._best_document_id(scored)
        text = self._format_search_text(query, sources)
        return json.dumps({"text": text, "sources": sources, "focus_document_id": focus_document_id})

    def _lexical_search_response(self, query: str, top_k: int) -> str:
        document_ids = [d.id for d in self._rag_documents]
        chunks = list(
            self.db.scalars(
                select(DocumentChunk).where(DocumentChunk.document_id.in_(document_ids))
            )
        )
        if not chunks:
            return json.dumps({"text": "No document chunks found.", "sources": []})

        document_names = {d.id: d.name for d in self._rag_documents}
        scored = [
            (chunk, document_names.get(chunk.document_id, chunk.document_id), self._lexical_score(query, chunk.content))
            for chunk in chunks
        ]
        scored.sort(key=lambda x: x[2], reverse=True)
        top_chunks = scored[:top_k]

        sources = [
            {
                "id": chunk.id,
                "document": name,
                "page": chunk.page_no,
                "chunk": chunk.chunk_index,
                "score": round(score, 4),
                "snippet": " ".join((chunk.content or "").split())[:220],
            }
            for chunk, name, score in top_chunks
        ]

        focus_document_id = self._best_document_id(scored)
        text = self._format_search_text(query, sources)
        return json.dumps({"text": text, "sources": sources, "focus_document_id": focus_document_id})

    def lookup_knowledge_graph(self, entity_name: str, depth: int) -> str:
        kg_service = KgService(self.db)
        document_id = self._best_document_id([])

        search_result = kg_service.search(query=entity_name, document_id=document_id, limit=5)
        if not search_result.items:
            return json.dumps({"text": f"No entity found for '{entity_name}' in the knowledge graph.", "graph": None})

        top_item = search_result.items[0]
        graph: GraphResponse = kg_service.graph(
            document_id=top_item.document_id,
            focus_entity_id=top_item.id,
            hops=depth,
            limit=self.effective_settings.graph_node_limit,
        )

        graph_dict = graph.model_dump() if graph else None
        entity_desc = f"Entity: {top_item.name}"
        if top_item.type:
            entity_desc += f" (type: {top_item.type})"
        if graph and graph.nodes:
            entity_desc += f" — {len(graph.nodes)} related nodes, {len(graph.edges)} relationships found."

        return json.dumps({
            "text": entity_desc,
            "focus_entity_id": top_item.id,
            "focus_entity_label": top_item.name,
            "graph": graph_dict,
        })

    def list_available_documents(self) -> str:
        ready_docs = [
            d for d in self.documents
            if d.status == "ready" and d.deleted_at is None
        ]
        if not ready_docs:
            return json.dumps({"text": "No documents available in the knowledge base.", "documents": []})

        doc_list = [
            {
                "id": d.id,
                "name": d.name,
                "type": d.current_indexing_type or "rag",
                "created": d.created_at.isoformat() if d.created_at else None,
            }
            for d in ready_docs
        ]

        text_parts = ["Available documents:"]
        for doc in doc_list:
            text_parts.append(f"- {doc['name']} (type: {doc['type']})")
        text = "\n".join(text_parts)

        return json.dumps({"text": text, "documents": doc_list, "count": len(doc_list)})

    def _lexical_score(self, query: str, content: str) -> float:
        query_terms = {term.lower() for term in TOKEN_PATTERN.findall(query)}
        if not query_terms:
            return 0.0
        content_terms = {term.lower() for term in TOKEN_PATTERN.findall(content)}
        return len(query_terms & content_terms) / len(query_terms)

    def _best_document_id(self, scored: list[tuple[object, str, float]]) -> str | None:
        doc_scores: dict[str, float] = {}
        if scored:
            for chunk, _, score in scored:
                doc_id = chunk.document_id
                if doc_id not in doc_scores or score > doc_scores[doc_id]:
                    doc_scores[doc_id] = score
        if doc_scores:
            best = max(doc_scores.items(), key=lambda x: x[1])
            return best[0]
        if self.documents:
            return self.documents[0].id
        return None

    def _format_search_text(self, query: str, sources: list[dict]) -> str:
        if not sources:
            return f"No relevant results found for '{query}'."
        lines = [f"Found {len(sources)} result(s) for '{query}':"]
        for i, s in enumerate(sources, 1):
            lines.append(f"[{i}] {s['document']} (score: {s['score']}) — {s['snippet']}")
        return "\n".join(lines)
