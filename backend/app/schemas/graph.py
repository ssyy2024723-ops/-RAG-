from __future__ import annotations

from pydantic import BaseModel, Field


class GraphSearchItem(BaseModel):
    id: str
    name: str
    type: str = "Entity"
    relation: str = "related"
    score: float = 0.0
    document_id: str | None = None
    is_primary: bool = False
    mention_count: int = 0
    aliases: list[str] = Field(default_factory=list)


class GraphSearchResponse(BaseModel):
    items: list[GraphSearchItem] = Field(default_factory=list)
    document_id: str | None = None


class GraphNode(BaseModel):
    id: str
    label: str
    type: str = "entity"
    document_id: str | None = None
    description: str | None = None
    aliases: list[str] = Field(default_factory=list)
    mention_count: int = 0
    chunk_count: int = 0
    chapter_coverage: float = 0.0
    score: float = 0.0
    is_primary: bool = False
    is_focus: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str
    label: str = "related"
    display_label: str | None = None
    display_confidence: float | None = None
    display_source: str | None = None
    score: float = 0.0
    description: str | None = None
    evidence: str | None = None
    evidence_count: int = 0


class GraphResponse(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    document_id: str | None = None
    focus_entity_id: str | None = None
    focus_entity_label: str | None = None
    graph_depth: int = 1
    node_limit: int = 12
