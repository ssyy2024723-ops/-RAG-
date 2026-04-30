from __future__ import annotations

from langgraph.graph import MessagesState


class AgentState(MessagesState):
    retrieved_sources: list[dict]
    focus_document_id: str | None
    focus_entity_id: str | None

    focus_entity_label: str | None
    graph_data: dict | None
