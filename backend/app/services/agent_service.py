from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from langchain_core.messages import HumanMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import create_agent_graph, create_llm, create_sqlite_checkpointer
from app.agent.state import AgentState
from app.agent.tool_impls import ToolImplementations
from app.models.auth import User
from app.models.document import Document
from app.schemas.chat import ChatRequest, ChatResponse, SourceItem
from app.schemas.graph import GraphResponse
from app.schemas.settings import RuntimeSettingsSnapshot
from app.services.chat_service import ChatService
from app.services.graph_enhancement import enhance_runtime_graph
from app.services.llm_service import LlmService
from app.services.settings_service import SettingsService

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_checkpointer():
    return create_sqlite_checkpointer()


class AgentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._chat_service = ChatService(db)
        self._settings_service = SettingsService(db)
        self._llm_service = LlmService()

    def ask(self, payload: ChatRequest, *, user: User | None = None) -> ChatResponse:
        effective_settings = self._settings_service.resolve_chat_settings(payload, user=user)

        if not effective_settings.llm_api_key or not effective_settings.llm_api_base:
            return self._chat_service.ask(payload, user=user)

        documents = self._list_ready_documents(payload.indexing_type)

        if payload.selected_documents:
            selected_ids = set(payload.selected_documents)
            documents = [d for d in documents if d.id in selected_ids]

        tools_impl = ToolImplementations(self.db, effective_settings, documents)

        llm = create_llm(
            api_base=effective_settings.llm_api_base,
            api_key=effective_settings.llm_api_key or "",
            model_name=effective_settings.llm_model,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        )

        agent = create_agent_graph(
            llm=llm,
            search_fn=tools_impl.search_knowledge_base,
            kg_fn=tools_impl.lookup_knowledge_graph,
            list_docs_fn=tools_impl.list_available_documents,
            lightrag_fn=tools_impl.search_lightrag,
            checkpointer=_get_checkpointer(),
        )

        thread_id = payload.session_id or "default"
        config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 10}

        initial_state: dict[str, Any] = {
            "messages": [HumanMessage(content=payload.question)],
            "retrieved_sources": [],
            "focus_document_id": None,
            "focus_entity_id": None,
            "focus_entity_label": None,
            "graph_data": None,
        }

        try:
            result: AgentState = agent.invoke(initial_state, config)
        except Exception as exc:
            logger.warning("Agent invocation failed, falling back to ChatService: %s", exc)
            return self._chat_service.ask(payload, user=user)

        messages = result.get("messages", [])
        answer = self._extract_answer(messages)
        sources = self._build_sources_from_agent(result) if effective_settings.include_sources else []
        graph = self._build_graph_from_agent(result, effective_settings, payload.question, answer)
        focus_entity_id = result.get("focus_entity_id")
        focus_entity_label = result.get("focus_entity_label")
        focus_document_id = result.get("focus_document_id")

        return ChatResponse(
            answer=answer,
            sources=sources,
            graph=graph,
            applied_settings=effective_settings.redacted_copy(),
            focus_entity_id=focus_entity_id,
            focus_entity_label=focus_entity_label,
            focus_document_id=focus_document_id,
        )

    def _extract_answer(self, messages: list) -> str:
        from langchain_core.messages import AIMessage

        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
                return str(msg.content).strip()
        return "No response generated."

    def _build_sources_from_agent(self, result: AgentState) -> list[SourceItem]:
        raw_sources = result.get("retrieved_sources", []) or []
        items: list[SourceItem] = []
        seen: set[str] = set()
        for src in raw_sources:
            if not isinstance(src, dict):
                continue
            sid = src.get("id", "")
            if sid in seen:
                continue
            seen.add(sid)
            items.append(
                SourceItem(
                    id=str(src.get("id", "")),
                    document=str(src.get("document", "")),
                    page=src.get("page"),
                    chunk=src.get("chunk"),
                    score=float(src.get("score", 0)),
                    snippet=str(src.get("snippet", "")),
                )
            )
        return items

    def _build_graph_from_agent(
        self,
        result: AgentState,
        effective_settings: RuntimeSettingsSnapshot,
        question: str,
        answer: str,
    ) -> GraphResponse | None:
        graph_data = result.get("graph_data")
        if not isinstance(graph_data, dict):
            return None

        try:
            graph = GraphResponse(**graph_data)
        except Exception:
            return None

        if not graph.edges:
            return graph

        return enhance_runtime_graph(
            graph=graph,
            question=question,
            answer=answer,
            model_name=effective_settings.llm_model,
            llm_service=self._llm_service,
            llm_api_base=effective_settings.llm_api_base,
            llm_api_key=effective_settings.llm_api_key,
            focus_entity_label=result.get("focus_entity_label"),
        )

    def _list_ready_documents(self, indexing_type: str | None = None) -> list[Document]:
        normalized = (indexing_type or "").strip().lower() or None
        stmt = (
            select(Document)
            .where(Document.deleted_at.is_(None), Document.status == "ready")
            .order_by(Document.updated_at.desc())
        )
        if normalized:
            stmt = stmt.where(Document.current_indexing_type == normalized)
        return list(self.db.scalars(stmt))
