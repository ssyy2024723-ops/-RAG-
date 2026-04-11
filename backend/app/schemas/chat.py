from __future__ import annotations

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.graph import GraphResponse
from app.schemas.settings import RuntimeSettingsSnapshot, normalize_lightrag_query_mode


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    question: str
    retrieval_document_count: int | None = Field(default=None, ge=1, le=100)
    top_k_chunks: int | None = Field(
        default=None,
        ge=1,
        le=20,
        validation_alias=AliasChoices("top_k_chunks", "top_k"),
    )
    rerank_top_n: int | None = Field(default=None, ge=1, le=100)
    use_rerank: bool | None = None
    include_sources: bool | None = None
    parser: str | None = None
    model: str | None = None
    embedding_model: str | None = None
    rerank_model: str | None = None
    indexing_type: str | None = None
    selected_documents: list[str] = Field(default_factory=list)
    collection: str = "public"
    retrieval_mode: str | None = None
    lightrag_query_mode: str | None = None
    graph_node_limit: int | None = Field(default=None, ge=4, le=40)
    graph_focus_depth: int | None = Field(default=None, ge=1, le=2)
    session_id: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None

    @model_validator(mode="after")
    def validate_rerank_settings(self) -> "ChatRequest":
        if (
            self.top_k_chunks is not None
            and self.rerank_top_n is not None
            and self.rerank_top_n < self.top_k_chunks
        ):
            raise ValueError("rerank_top_n must be greater than or equal to top_k_chunks.")
        return self

    @field_validator("lightrag_query_mode", mode="before")
    @classmethod
    def normalize_lightrag_query_mode_value(cls, value: object) -> str | None:
        if value is None:
            return None
        return normalize_lightrag_query_mode(value)


class SourceItem(BaseModel):
    id: str
    document: str
    page: int | str | None = None
    chunk: int | str | None = None
    score: float
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem] = Field(default_factory=list)
    graph: GraphResponse | None = None
    applied_settings: RuntimeSettingsSnapshot | None = None
    focus_entity_id: str | None = None
    focus_entity_label: str | None = None
    focus_document_id: str | None = None
