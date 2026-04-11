from __future__ import annotations

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


ALLOWED_RETRIEVAL_MODES = {"hybrid", "keyword", "vector", "lightrag"}
ALLOWED_LIGHTRAG_QUERY_MODES = {"local", "global", "hybrid", "naive", "mix", "bypass"}
ALLOWED_CHUNK_UNITS = {"characters"}
SENSITIVE_SETTING_FIELDS = {"llm_api_key", "embedding_api_key", "rerank_api_key"}


def normalize_embedding_dimension(value: object) -> str:
    if value is None:
        return "auto"
    if isinstance(value, int):
        if value <= 0:
            raise ValueError("embedding_dimension must be a positive integer or 'auto'.")
        return str(value)

    normalized = str(value).strip().lower()
    if not normalized:
        return "auto"
    if normalized == "auto":
        return normalized
    if normalized.isdigit() and int(normalized) > 0:
        return str(int(normalized))
    raise ValueError("embedding_dimension must be a positive integer or 'auto'.")


def normalize_lightrag_query_mode(value: object) -> str:
    normalized = str(value or "").strip().lower() or "hybrid"
    if normalized not in ALLOWED_LIGHTRAG_QUERY_MODES:
        raise ValueError(
            f"lightrag_query_mode must be one of: {', '.join(sorted(ALLOWED_LIGHTRAG_QUERY_MODES))}."
        )
    return normalized


def normalize_optional_secret(value: object) -> str | None:
    if value is None:
        return None
    normalized = str(value).strip()
    return normalized or None


def redact_sensitive_settings(data: dict[str, object] | None) -> dict[str, object] | None:
    if not isinstance(data, dict):
        return None
    redacted = dict(data)
    for field in SENSITIVE_SETTING_FIELDS:
        if field in redacted:
            redacted[field] = None
    return redacted


class RuntimeSettingsSnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    llm_model: str
    llm_api_base: str = ""
    llm_api_key: str | None = None
    embedding_model: str
    embedding_api_base: str = ""
    embedding_api_key: str | None = None
    rerank_model: str
    rerank_api_base: str = ""
    rerank_api_key: str | None = None
    parser: str
    retrieval_document_count: int = Field(default=10, ge=1, le=100)
    top_k_chunks: int = Field(default=5, ge=1, le=20, validation_alias=AliasChoices("top_k_chunks", "top_k"))
    rerank_top_n: int = Field(default=20, ge=1, le=100)
    use_rerank: bool = True
    include_sources: bool = True
    retrieval_mode: str = "hybrid"
    lightrag_query_mode: str = "hybrid"
    chunk_size: int = Field(default=500, ge=100, le=4000)
    chunk_overlap: int = Field(default=80, ge=0, le=2000)
    chunk_unit: str = "characters"
    embedding_dimension: str = "auto"
    processing_timeout_seconds: int = Field(default=600, ge=60, le=7200)
    lightrag_llm_max_async: int = Field(default=8, ge=1, le=32)
    lightrag_embedding_batch_num: int = Field(default=64, ge=1, le=256)
    embedding_batch_size: int = Field(default=64, ge=1, le=256)
    graph_node_limit: int = Field(default=12, ge=4, le=40)
    graph_focus_depth: int = Field(default=1, ge=1, le=2)

    @field_validator("llm_model", "embedding_model", "rerank_model", "parser", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> str:
        normalized = str(value or "").strip()
        if not normalized:
            raise ValueError("This field cannot be empty.")
        return normalized

    @field_validator("llm_api_base", "embedding_api_base", "rerank_api_base", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> str:
        return str(value or "").strip()

    @field_validator("llm_api_key", "embedding_api_key", "rerank_api_key", mode="before")
    @classmethod
    def strip_optional_secret(cls, value: object) -> str | None:
        return normalize_optional_secret(value)

    @field_validator("retrieval_mode", mode="before")
    @classmethod
    def normalize_retrieval_mode(cls, value: object) -> str:
        normalized = str(value or "").strip().lower() or "hybrid"
        if normalized not in ALLOWED_RETRIEVAL_MODES:
            raise ValueError(f"retrieval_mode must be one of: {', '.join(sorted(ALLOWED_RETRIEVAL_MODES))}.")
        return normalized

    @field_validator("lightrag_query_mode", mode="before")
    @classmethod
    def normalize_lightrag_query_mode_value(cls, value: object) -> str:
        return normalize_lightrag_query_mode(value)

    @field_validator("chunk_unit", mode="before")
    @classmethod
    def normalize_chunk_unit(cls, value: object) -> str:
        normalized = str(value or "").strip().lower() or "characters"
        if normalized not in ALLOWED_CHUNK_UNITS:
            raise ValueError(f"chunk_unit must be one of: {', '.join(sorted(ALLOWED_CHUNK_UNITS))}.")
        return normalized

    @field_validator("embedding_dimension", mode="before")
    @classmethod
    def normalize_embedding_dimension_value(cls, value: object) -> str:
        return normalize_embedding_dimension(value)

    @model_validator(mode="after")
    def validate_setting_ranges(self) -> "RuntimeSettingsSnapshot":
        if self.rerank_top_n < self.top_k_chunks:
            raise ValueError("rerank_top_n must be greater than or equal to top_k_chunks.")
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        return self

    def configured_embedding_dimension(self) -> int | None:
        return None if self.embedding_dimension == "auto" else int(self.embedding_dimension)

    def redacted_copy(self) -> "RuntimeSettingsSnapshot":
        return self.model_copy(update={field: None for field in SENSITIVE_SETTING_FIELDS})

    def redacted_dump(self) -> dict[str, object]:
        return self.redacted_copy().model_dump()


class SettingsResponse(RuntimeSettingsSnapshot):
    pass


class SettingsUpdateRequest(SettingsResponse):
    pass
