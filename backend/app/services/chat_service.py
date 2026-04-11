from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ServiceError
from app.models.auth import User
from app.models.document import Document, DocumentChunk
from app.schemas.chat import ChatRequest, ChatResponse, SourceItem
from app.schemas.graph import GraphEdge, GraphResponse
from app.schemas.settings import RuntimeSettingsSnapshot
from app.services.embedding_service import EmbeddingService
from app.services.kg_service import KgService
from app.services.lightrag_service import LightRagChunkHit, LightRagService
from app.services.llm_service import LlmService
from app.services.rerank_service import RerankService
from app.services.settings_service import SettingsService


TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,8}|[A-Za-z][A-Za-z0-9_-]{2,}")
SUPPORTED_CHAT_INDEXING_TYPES = {"rag", "lightrag"}
GRAPH_RELATION_DISPLAY_LABELS = {
    "related": "关联",
    "relation": "关系",
    "relationship": "关系",
    "connected": "连接",
    "connected_to": "连接",
    "associated_with": "相关",
    "match": "匹配",
    "focus": "焦点",
    "located_in": "位于",
    "location_of": "位置",
    "part_of": "属于",
    "belongs_to": "属于",
    "contains": "包含",
    "member_of": "成员",
    "works_for": "任职于",
    "friend_of": "朋友",
    "friendship": "朋友",
    "friend": "朋友",
    "family": "家人",
    "parent_of": "父母",
    "child_of": "子女",
    "spouse": "爱人/伴侣",
    "spouse_of": "爱人/伴侣",
    "partner": "爱人/伴侣",
    "partner_of": "爱人/伴侣",
    "romantic_partner": "爱人/伴侣",
    "lover": "爱人/伴侣",
    "husband": "爱人/伴侣",
    "wife": "爱人/伴侣",
    "boyfriend": "爱人/伴侣",
    "girlfriend": "爱人/伴侣",
    "colleague_of": "同事/同学",
    "colleague": "同事/同学",
    "classmate": "同事/同学",
    "conflict_with": "冲突",
    "conflict": "冲突",
    "accusation": "指责",
    "acceptance": "接纳",
    "admiration": "仰慕",
    "affection": "感情",
    "care": "照料",
    "closeness": "亲近",
    "concern": "关心",
    "communication": "交流",
    "assistance": "帮助",
    "advice": "劝导",
    "business": "生意往来",
    "association": "关联",
    "author": "作者",
    "authorship": "作者",
    "hosting": "发布/托管",
    "employer_employee": "雇佣",
    "employer_employee_relation": "雇佣",
    "family_integration": "家人接纳",
    "initial_contact": "初识",
    "character": "角色",
    "literary_context": "作品背景",
    "adaptation": "改编",
    "mentions": "提及",
    "appears_in": "出现于",
    "happens_at": "发生于",
}
GENERIC_GRAPH_RELATION_KEYS = {
    "related",
    "relation",
    "relationship",
    "connected",
    "connected_to",
    "associated_with",
    "admiration",
    "affection",
    "care",
    "closeness",
    "concern",
    "communication",
    "assistance",
    "advice",
    "business",
    "association",
}
GRAPH_RELATION_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("父女", (r"\bfather and daughter\b", "父女")),
    ("父子", (r"\bfather and son\b", "父子")),
    ("母女", (r"\bmother and daughter\b", "母女")),
    ("母子", (r"\bmother and son\b", "母子")),
    ("兄弟姐妹", (r"\bsiblings\b", "兄弟", "姐妹", "姐弟", "兄妹")),
    ("爱人/伴侣", (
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
    )),
    ("师生", (r"\bteacher\b", r"\bstudent\b", "老师", "学生", "师生")),
    ("雇佣", (r"\bemployer\b", r"\bemployee\b", "老板", "店员", "伙计", "雇员", "雇佣", "员工")),
    ("同事/同学", (r"\bclassmate\b", r"\bcolleague\b", r"\bcoworker\b", r"\bco-worker\b", "同学", "同事", "同桌", "室友")),
    ("朋友", (r"\bfriend\w*\b", "朋友", "友谊", "好友")),
    ("家人", (r"\bfamily\b", r"\bparent and child\b", "家人", "父亲", "母亲", "儿子", "女儿", "哥哥", "姐姐", "弟弟", "妹妹")),
    ("冲突", (r"\bconflict\b", r"\baccus\w*\b", r"\bblackmail\b", r"\bextortion\b", r"\bthreat\w*\b", r"\brival\w*\b", r"\btension\b", "冲突", "争执", "争吵", "威胁", "勒索", "对立", "敌对", "矛盾")),
    ("照料", (r"\bcare\b", r"\bcaregiving\b", r"\bcaretaking\b", "照料", "照顾", "照看", "照护")),
    ("帮助", (r"\bassistance\b", r"\bhelp\w*\b", r"\bsupport\w*\b", "帮助", "支持", "援助")),
    ("劝导", (r"\badvice\b", r"\bencourage\w*\b", "劝导", "建议", "鼓励")),
    ("作者", (r"\bauthor\b", "作者")),
    ("发布/托管", (r"\bhost\w*\b", r"\bpublish\w*\b", "发布", "托管")),
    ("位于", (r"\blocated in\b", r"\blocation\b", "位于")),
)
RUNTIME_GRAPH_RELATION_CANDIDATE_LIMIT = 12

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
        if not graph.edges:
            return graph

        node_labels = {node.id: node.label for node in graph.nodes}
        node_types = {node.id: (node.type or "").strip().lower() for node in graph.nodes}
        enhanced_edges: list[GraphEdge] = []
        llm_candidates: list[dict[str, object]] = []

        for index, edge in enumerate(graph.edges):
            source_label = node_labels.get(edge.source, edge.source)
            target_label = node_labels.get(edge.target, edge.target)
            source_type = node_types.get(edge.source, "")
            target_type = node_types.get(edge.target, "")
            display_label, confidence, display_source = self._heuristic_relation_label(
                edge=edge,
                source_label=source_label,
                target_label=target_label,
                source_type=source_type,
                target_type=target_type,
            )
            enhanced_edge = edge.model_copy(
                update={
                    "display_label": display_label,
                    "display_confidence": confidence,
                    "display_source": display_source,
                }
            )
            enhanced_edges.append(enhanced_edge)
            if self._should_request_relation_enhancement(edge=edge, display_label=display_label, confidence=confidence):
                llm_candidates.append(
                    {
                        "edge_index": index,
                        "source": source_label,
                        "source_type": source_type,
                        "target": target_label,
                        "target_type": target_type,
                        "label": edge.label,
                        "display_label": display_label,
                        "description": edge.description or "",
                        "evidence": edge.evidence or "",
                        "score": edge.score,
                    }
                )

        if llm_candidates:
            llm_results = self._llm_relation_enhancements(
                question=question,
                focus_entity_label=focus_entity_label,
                model_name=model_name,
                llm_api_base=llm_api_base,
                llm_api_key=llm_api_key,
                candidates=llm_candidates[:RUNTIME_GRAPH_RELATION_CANDIDATE_LIMIT],
            )
            for result in llm_results:
                edge_index = result.get("edge_index")
                display_label = str(result.get("display_label") or "").strip()
                confidence = self._normalize_confidence(result.get("confidence"))
                if not isinstance(edge_index, int) or edge_index < 0 or edge_index >= len(enhanced_edges):
                    continue
                if not display_label:
                    continue
                current_edge = enhanced_edges[edge_index]
                current_confidence = self._normalize_confidence(current_edge.display_confidence)
                if current_edge.display_source != "heuristic" and confidence + 0.05 < current_confidence:
                    continue
                if current_edge.display_source == "heuristic" and confidence < 0.55:
                    continue
                enhanced_edges[edge_index] = current_edge.model_copy(
                    update={
                        "display_label": display_label[:16],
                        "display_confidence": confidence,
                        "display_source": "llm",
                    }
                )

        return graph.model_copy(update={"edges": enhanced_edges})

    def _heuristic_relation_label(
        self,
        *,
        edge: GraphEdge,
        source_label: str,
        target_label: str,
        source_type: str,
        target_type: str,
    ) -> tuple[str | None, float, str | None]:
        normalized = self._normalize_relation_key(edge.label)
        mapped = GRAPH_RELATION_DISPLAY_LABELS.get(normalized)
        if mapped:
            confidence = 0.76 if normalized in GENERIC_GRAPH_RELATION_KEYS else 0.84
            return mapped, confidence, "heuristic"

        combined_text = "\n".join(
            filter(
                None,
                [
                    str(edge.label or "").strip(),
                    str(edge.description or "").strip(),
                    str(edge.evidence or "").strip(),
                    source_label,
                    target_label,
                ],
            )
        ).lower()

        for display_label, patterns in GRAPH_RELATION_RULES:
            if self._matches_relation_patterns(combined_text, patterns):
                confidence = 0.74
                if display_label in {"父女", "父子", "母女", "母子", "兄弟姐妹", "爱人/伴侣", "师生", "雇佣"}:
                    confidence = 0.82
                if source_type != "person" or target_type != "person":
                    confidence = min(confidence, 0.68)
                return display_label, confidence, "heuristic"

        raw_label = str(edge.label or "").strip()
        if raw_label and re.search(r"[\u4e00-\u9fff]", raw_label):
            return raw_label[:16], 0.72, "heuristic"
        return None, 0.0, None

    def _should_request_relation_enhancement(
        self,
        *,
        edge: GraphEdge,
        display_label: str | None,
        confidence: float,
    ) -> bool:
        if confidence >= 0.9:
            return False
        normalized = self._normalize_relation_key(edge.label)
        if normalized in GENERIC_GRAPH_RELATION_KEYS:
            return True
        if not display_label:
            return True
        return bool(edge.description or edge.evidence)

    def _llm_relation_enhancements(
        self,
        *,
        question: str,
        focus_entity_label: str | None,
        model_name: str,
        llm_api_base: str | None,
        llm_api_key: str | None,
        candidates: list[dict[str, object]],
    ) -> list[dict[str, object]]:
        if not candidates:
            return []

        lines = [
            "User question (focus hint only):",
            question.strip(),
            "",
            f"Focus entity: {(focus_entity_label or '').strip() or 'unknown'}",
            "",
            "Edges:",
        ]
        for item in candidates:
            lines.extend(
                [
                    f"[{item['edge_index']}] {item['source']} -> {item['target']}",
                    f"[{item['edge_index']}] node_types: {item['source_type'] or '-'} -> {item['target_type'] or '-'}",
                    f"[{item['edge_index']}] current_label: {item['label']}",
                    f"[{item['edge_index']}] current_display: {item['display_label'] or '-'}",
                    f"[{item['edge_index']}] description: {self._truncate(str(item['description'] or ''), 280)}",
                    f"[{item['edge_index']}] evidence: {self._truncate(str(item['evidence'] or ''), 180)}",
                    "",
                ]
            )
        lines.extend(
            [
                "Return strict JSON only in this format:",
                '{"relations":[{"edge_index":0,"display_label":"爱人/伴侣","confidence":0.93}]}',
                "Rules:",
                "1. display_label must be a short Chinese relation label, ideally 2-8 characters.",
                "2. Prefer concrete relations such as 爱人/伴侣, 单恋/好感, 父女, 母子, 兄弟姐妹, 师生, 同事/同学, 雇佣, 家人接纳, 朋友, 冲突, 指责, 照料, 角色, 作者, 地点关联, 生意往来.",
                "3. Judge each edge independently using its own label, description, evidence, and node names.",
                "4. If one endpoint is not a person, avoid kinship or romantic labels unless the edge evidence makes that unmistakable.",
                "5. Do not reuse one relation across unrelated edges just because the overall answer mentions it.",
                "6. If uncertain, keep the label broad but still in Chinese.",
                "7. Do not explain your reasoning.",
            ]
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You improve knowledge graph relation labels for UI display. "
                    "Always return strict JSON and never include markdown."
                ),
            },
            {
                "role": "user",
                "content": "\n".join(lines),
            },
        ]
        try:
            raw = self.llm_service.complete(
                messages=messages,
                model_name=model_name,
                temperature=0.0,
                max_tokens=700,
                api_base=llm_api_base,
                api_key=llm_api_key,
            )
        except Exception as exc:
            logger.warning("Runtime graph relation enhancement request failed: %s", exc)
            return []

        payload = self._parse_json_payload(raw)
        relations = payload.get("relations") if isinstance(payload, dict) else None
        if not isinstance(relations, list):
            return []
        normalized: list[dict[str, object]] = []
        for item in relations:
            if not isinstance(item, dict):
                continue
            edge_index = item.get("edge_index")
            try:
                edge_index = int(edge_index)
            except (TypeError, ValueError):
                continue
            display_label = str(item.get("display_label") or "").strip()
            if not display_label:
                continue
            normalized.append(
                {
                    "edge_index": edge_index,
                    "display_label": display_label[:16],
                    "confidence": self._normalize_confidence(item.get("confidence")),
                }
            )
        return normalized

    def _parse_json_payload(self, value: str) -> dict[str, object] | list[object] | None:
        text = str(value or "").strip()
        if not text:
            return None
        candidates = [text]
        fenced_match = re.search(r"```(?:json)?\s*(.+?)\s*```", text, re.IGNORECASE | re.DOTALL)
        if fenced_match:
            candidates.insert(0, fenced_match.group(1).strip())
        object_match = re.search(r"(\{.*\})", text, re.DOTALL)
        if object_match:
            candidates.append(object_match.group(1).strip())
        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, (dict, list)):
                return parsed
        return None

    def _normalize_relation_key(self, value: str | None) -> str:
        return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "_", str(value or "").strip().lower()).strip("_")

    def _matches_relation_patterns(self, text: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)

    def _normalize_confidence(self, value: object) -> float:
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, min(numeric, 1.0))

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
        chunks = list(self.db.scalars(select(DocumentChunk).where(DocumentChunk.document_id.in_(document_ids))))
        if not chunks:
            return []

        if query_embedding:
            chunks = self._filter_compatible_chunks(chunks, query_embedding, effective_settings)
            if not chunks:
                return []

        names = {document.id: document.name for document in documents}
        ranked = [
            RankedChunk(
                chunk=chunk,
                document_name=names.get(chunk.document_id, chunk.document_id),
                score=self._score(question, query_embedding, chunk),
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

        candidate_document_set = set(candidate_document_ids)
        candidate_ranked = [item for item in ranked if item.chunk.document_id in candidate_document_set]
        positive_ranked = [item for item in candidate_ranked if item.score > 0]
        if positive_ranked:
            positive_ranked.sort(key=lambda item: item.score, reverse=True)
            return positive_ranked[: self._candidate_chunk_limit(effective_settings)]

        document_order = {document_id: index for index, document_id in enumerate(candidate_document_ids)}
        fallback_ranked = sorted(
            candidate_ranked,
            key=lambda item: (
                document_order.get(item.chunk.document_id, len(candidate_document_ids)),
                item.chunk.chunk_index,
            ),
        )
        return [
            RankedChunk(
                chunk=item.chunk,
                document_name=item.document_name,
                score=0.05,
            )
            for item in fallback_ranked[: self._candidate_chunk_limit(effective_settings)]
        ]

    def _filter_compatible_chunks(
        self,
        chunks: list[DocumentChunk],
        query_embedding: list[float],
        effective_settings: RuntimeSettingsSnapshot,
    ) -> list[DocumentChunk]:
        compatible: list[DocumentChunk] = []
        incompatible_signatures: Counter[str] = Counter()
        missing_embedding = 0
        expected_provider = self.embedding_service.resolve_provider_name(
            api_base=effective_settings.embedding_api_base,
            api_key=effective_settings.embedding_api_key,
        )
        expected_model = effective_settings.embedding_model.strip()
        expected_dim = len(query_embedding)

        for chunk in chunks:
            metadata = self._chunk_embedding_metadata(chunk)
            vector = metadata["embedding"]
            if not vector:
                missing_embedding += 1
                continue

            provider = metadata["provider"] or "unknown"
            model = metadata["model"] or "unknown"
            dimensions = len(vector)
            provider_matches = provider in {"", "unknown", expected_provider}
            model_matches = model in {"", "unknown", expected_model}
            dim_matches = dimensions == expected_dim

            if provider_matches and model_matches and dim_matches:
                compatible.append(chunk)
                continue

            incompatible_signatures[f"{provider}/{model}/{dimensions}d"] += 1

        if compatible:
            return compatible

        details: list[str] = []
        if incompatible_signatures:
            details.append(
                "existing chunk embeddings: "
                + ", ".join(
                    f"{signature} x{count}" for signature, count in incompatible_signatures.most_common(3)
                )
            )
        if missing_embedding:
            details.append(f"chunks without embeddings: {missing_embedding}")

        detail_text = "; ".join(details) if details else "existing chunk embeddings are unavailable"
        raise ServiceError(
            status_code=409,
            code="DOCUMENT_REPROCESS_REQUIRED",
            message=(
                "Selected documents must be reprocessed before chat. "
                f"Current embedding expects {expected_provider}/{expected_model}/{expected_dim}d, but {detail_text}."
            ),
        )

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

    def _score(self, question: str, query_embedding: list[float], chunk: DocumentChunk) -> float:
        question_terms = {term.lower() for term in TOKEN_PATTERN.findall(question)}
        content_terms = {term.lower() for term in TOKEN_PATTERN.findall(chunk.content)}
        lexical_score = 0.0 if not question_terms else len(question_terms & content_terms) / len(question_terms)

        chunk_embedding = self._extract_embedding(chunk)
        if not query_embedding or not chunk_embedding:
            return lexical_score

        vector_score = self._cosine_similarity(query_embedding, chunk_embedding)
        return (vector_score * 0.75) + (lexical_score * 0.25)

    def _extract_embedding(self, chunk: DocumentChunk) -> list[float]:
        if not chunk.metadata_json:
            return []
        try:
            metadata = json.loads(chunk.metadata_json)
        except json.JSONDecodeError:
            return []
        embedding = metadata.get("embedding")
        if not isinstance(embedding, list):
            return []
        return [float(value) for value in embedding]

    def _chunk_embedding_metadata(self, chunk: DocumentChunk) -> dict[str, object]:
        if not chunk.metadata_json:
            return {
                "embedding": [],
                "provider": "",
                "model": "",
            }
        try:
            metadata = json.loads(chunk.metadata_json)
        except json.JSONDecodeError:
            return {
                "embedding": [],
                "provider": "",
                "model": "",
            }
        if not isinstance(metadata, dict):
            return {
                "embedding": [],
                "provider": "",
                "model": "",
            }

        embedding = metadata.get("embedding")
        if not isinstance(embedding, list):
            embedding = []
        provider = metadata.get("embedding_provider")
        model = metadata.get("embedding_model")
        return {
            "embedding": [float(value) for value in embedding],
            "provider": provider.strip().lower() if isinstance(provider, str) else "",
            "model": model.strip() if isinstance(model, str) else "",
        }

    def _cosine_similarity(self, left: list[float], right: list[float]) -> float:
        if not left or not right or len(left) != len(right):
            return 0.0
        numerator = sum(a * b for a, b in zip(left, right))
        left_norm = math.sqrt(sum(a * a for a in left))
        right_norm = math.sqrt(sum(b * b for b in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return max(0.0, numerator / (left_norm * right_norm))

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

    def _candidate_chunk_limit(self, effective_settings: RuntimeSettingsSnapshot) -> int:
        if not effective_settings.use_rerank:
            return effective_settings.top_k_chunks
        return max(effective_settings.top_k_chunks, effective_settings.rerank_top_n)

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
