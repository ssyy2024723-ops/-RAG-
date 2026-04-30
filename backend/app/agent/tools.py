from __future__ import annotations

from collections.abc import Callable

from langchain.tools import tool


def create_search_tool(fn: Callable[[str, int], str]):
    @tool
    def search_knowledge_base(query: str, top_k: int = 5) -> str:
        """Search the enterprise knowledge base for documents relevant to the query.

        Use this tool whenever the user asks a factual question that may be
        answered by enterprise documents. Returns matching chunks with metadata.

        Args:
            query: Search query string — be specific and use keywords.
            top_k: Number of results (default 5, max 20).
        """
        top_k = max(1, min(top_k, 20))
        return fn(query, top_k)

    return search_knowledge_base


def create_kg_tool(fn: Callable[[str, int], str]):
    @tool
    def lookup_knowledge_graph(entity_name: str, depth: int = 1) -> str:
        """Query the knowledge graph for entities and their relationships.

        Use this tool when the user asks about specific people, organizations,
        or how entities relate to each other in the documents.

        Args:
            entity_name: Name of the entity to look up.
            depth: Relationship hops (1 or 2).
        """
        depth = max(1, min(depth, 2))
        return fn(entity_name, depth)

    return lookup_knowledge_graph


def create_list_docs_tool(fn: Callable[[], str]):
    @tool
    def list_available_documents() -> str:
        """List all documents currently available in the knowledge base.

        Use this BEFORE searching when you don't know what documents exist,
        or when the user asks what documents are available.
        """
        return fn()

    return list_available_documents


def create_lightrag_search_tool(fn: Callable[[str, int], str]):
    @tool
    def search_lightrag(query: str, top_k: int = 5) -> str:
        """Search LightRAG-indexed documents using graph-enhanced retrieval.

        LightRAG documents use knowledge-graph-augmented indexing.
        Use this tool for documents indexed with the 'lightrag' type.
        For standard RAG documents, use search_knowledge_base instead.

        Args:
            query: Search query string.
            top_k: Number of results (default 5, max 20).
        """
        top_k = max(1, min(top_k, 20))
        return fn(query, top_k)

    return search_lightrag
