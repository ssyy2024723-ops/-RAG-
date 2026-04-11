from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ModelCard(BaseModel):
    id: str
    object: str = "model"
    owned_by: str = "enterprise-kg-fake-provider"


class ModelListResponse(BaseModel):
    object: str = "list"
    data: list[ModelCard]


class EmbeddingsRequest(BaseModel):
    model: str = "fake-embedding-v1"
    input: str | list[str]


class EmbeddingItem(BaseModel):
    object: str = "embedding"
    index: int
    embedding: list[float]


class EmbeddingsResponse(BaseModel):
    object: str = "list"
    data: list[EmbeddingItem]
    model: str
    usage: dict[str, int]


class RerankDocument(BaseModel):
    text: str


class RerankRequest(BaseModel):
    model: str = "fake-rerank-v1"
    query: str
    documents: list[str | RerankDocument]
    top_n: int | None = Field(default=None, ge=1)


class RerankResult(BaseModel):
    index: int
    relevance_score: float
    document: RerankDocument


class RerankResponse(BaseModel):
    id: str
    results: list[RerankResult]
    model: str


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"] = "user"
    content: str | list[Any]


class ChatCompletionsRequest(BaseModel):
    model: str = "fake-llm-v1"
    messages: list[ChatMessage]
    temperature: float | None = None
    max_tokens: int | None = None


class ChatChoiceMessage(BaseModel):
    role: str = "assistant"
    content: str


class ChatChoice(BaseModel):
    index: int = 0
    finish_reason: str = "stop"
    message: ChatChoiceMessage


class ChatCompletionsResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    model: str
    choices: list[ChatChoice]
    usage: dict[str, int]
