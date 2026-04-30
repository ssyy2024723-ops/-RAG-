from __future__ import annotations

import json
import logging
import sqlite3
import time
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from app.agent.state import AgentState
from app.agent.tools import create_kg_tool, create_lightrag_search_tool, create_list_docs_tool, create_search_tool

logger = logging.getLogger(__name__)

LLM_RETRY_MAX_ATTEMPTS = 3

SYSTEM_PROMPT = """\
You are an intelligent enterprise knowledge assistant. Answer user questions
based on the documents in the knowledge base.

## Available tools

1. **list_available_documents** — See what documents exist. Use first if unsure.
2. **search_knowledge_base** — Search standard RAG documents. Provide a specific query.
3. **search_lightrag** — Search LightRAG (graph-enhanced) documents.
4. **lookup_knowledge_graph** — Query entity relationships.

## Decision rules

- Greetings / small talk → respond directly (no tools).
- "What documents are there?" → list_available_documents.
- Factual question → search_knowledge_base. If the document list shows
  lightrag type, also try search_lightrag.
- Relationship / entity question → lookup_knowledge_graph.
- No results → try another query or state what's missing.

## Style

- Reply in the USER's language.
- Be concise. Only state facts from retrieved documents.
- Do not invent information.
"""


def create_agent_graph(
    llm: ChatOpenAI,
    search_fn: Callable[[str, int], str],
    kg_fn: Callable[[str, int], str],
    list_docs_fn: Callable[[], str],
    lightrag_fn: Callable[[str, int], str] | None = None,
    checkpointer=None,
):
    tools = [
        create_search_tool(search_fn),
        create_kg_tool(kg_fn),
        create_list_docs_tool(list_docs_fn),
    ]
    if lightrag_fn is not None:
        tools.append(create_lightrag_search_tool(lightrag_fn))
    tools_by_name = {t.name: t for t in tools}

    llm_with_tools = llm.bind_tools(tools)

    def call_model(state: AgentState) -> dict:
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        for attempt in range(LLM_RETRY_MAX_ATTEMPTS):
            try:
                response = llm_with_tools.invoke(messages)
                return {"messages": [response]}
            except Exception:
                if attempt == LLM_RETRY_MAX_ATTEMPTS - 1:
                    raise
                delay = min(2 ** attempt, 8)
                logger.warning(
                    "LLM call attempt %d/%d failed, retrying in %ds",
                    attempt + 1,
                    LLM_RETRY_MAX_ATTEMPTS,
                    delay,
                )
                time.sleep(delay)
        raise RuntimeError("call_model: retry loop exhausted")

    def tool_executor(state: AgentState) -> dict:
        last_msg = state["messages"][-1]
        if not isinstance(last_msg, AIMessage) or not last_msg.tool_calls:
            return {}

        tool_messages: list[ToolMessage] = []
        all_sources: list[dict] = list(state.get("retrieved_sources", []) or [])
        focus_doc_id: str | None = state.get("focus_document_id")
        focus_ent_id: str | None = state.get("focus_entity_id")
        focus_ent_label: str | None = state.get("focus_entity_label")
        graph_data: dict | None = state.get("graph_data")

        for tc in last_msg.tool_calls:
            tool = tools_by_name.get(tc["name"])
            if not tool:
                tool_messages.append(
                    ToolMessage(content=f"Unknown tool: {tc['name']}", tool_call_id=tc.get("id", ""))
                )
                continue

            try:
                result = tool.invoke(tc["args"])
            except Exception as exc:
                logger.exception("Tool %s failed", tc["name"])
                tool_messages.append(
                    ToolMessage(content=f"Tool error: {exc}", tool_call_id=tc.get("id", ""))
                )
                continue

            tool_messages.append(ToolMessage(content=result, tool_call_id=tc.get("id", "")))

            try:
                parsed = json.loads(result)
            except (json.JSONDecodeError, TypeError):
                continue

            if not isinstance(parsed, dict):
                continue

            if tc["name"] == "search_knowledge_base":
                if "sources" in parsed:
                    all_sources.extend(parsed["sources"])
                if "focus_document_id" in parsed:
                    focus_doc_id = parsed["focus_document_id"] or focus_doc_id

            if tc["name"] == "search_lightrag":
                if "sources" in parsed:
                    all_sources.extend(parsed["sources"])
                if "focus_document_id" in parsed:
                    focus_doc_id = parsed["focus_document_id"] or focus_doc_id

            if tc["name"] == "lookup_knowledge_graph":
                focus_ent_id = parsed.get("focus_entity_id")
                focus_ent_label = parsed.get("focus_entity_label")
                graph_data = parsed.get("graph")

        return {
            "messages": tool_messages,
            "retrieved_sources": all_sources,
            "focus_document_id": focus_doc_id,
            "focus_entity_id": focus_ent_id,
            "focus_entity_label": focus_ent_label,
            "graph_data": graph_data,
        }

    def should_continue(state: AgentState) -> str:
        last_msg = state["messages"][-1]
        if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
            return "tool_executor"
        return END

    builder = StateGraph(AgentState)
    builder.add_node("call_model", call_model)
    builder.add_node("tool_executor", tool_executor)
    builder.add_edge(START, "call_model")
    builder.add_conditional_edges("call_model", should_continue, {
        "tool_executor": "tool_executor",
        END: END,
    })
    builder.add_edge("tool_executor", "call_model")

    return builder.compile(checkpointer=checkpointer)


def create_sqlite_checkpointer(db_path: str | None = None):
    from app.core.config import get_settings

    from app.agent.config import DEFAULT_CHECKPOINT_PATH

    path = db_path or get_settings().agent_checkpoint_path or DEFAULT_CHECKPOINT_PATH
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")

    checkpointer = SqliteSaver(conn)

    try:
        conn.execute("DELETE FROM checkpoints WHERE julianday('now') - julianday(created_at) > 7")
        conn.commit()
    except Exception:
        pass

    return checkpointer


@lru_cache(maxsize=8)
def create_llm(
    *,
    api_base: str,
    api_key: str,
    model_name: str,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> ChatOpenAI:
    if not api_key:
        raise RuntimeError("LLM API key not configured.")
    kwargs: dict = {
        "model": model_name,
        "base_url": api_base,
        "api_key": api_key,
    }
    if "deepseek" in api_base.lower():
        kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
    if temperature is not None:
        kwargs["temperature"] = temperature
    else:
        kwargs["temperature"] = 0
    if max_tokens is not None:
        kwargs["max_tokens"] = max_tokens
    return ChatOpenAI(**kwargs)
