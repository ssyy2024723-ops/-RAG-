from __future__ import annotations

from fastapi import APIRouter

from app.schemas.fake_model_api import (
    ChatCompletionsRequest,
    ChatCompletionsResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    ModelListResponse,
    RerankRequest,
    RerankResponse,
)
from app.services.fake_model_api_service import FakeModelApiService


router = APIRouter(prefix="/v1", tags=["fake-model-api"])
service = FakeModelApiService()


@router.get("/models", response_model=ModelListResponse)
def list_models() -> ModelListResponse:
    return service.list_models()


@router.post("/embeddings", response_model=EmbeddingsResponse)
def create_embeddings(payload: EmbeddingsRequest) -> EmbeddingsResponse:
    return service.embeddings(payload)


@router.post("/rerank", response_model=RerankResponse)
def rerank(payload: RerankRequest) -> RerankResponse:
    return service.rerank(payload)


@router.post("/chat/completions", response_model=ChatCompletionsResponse)
def chat_completions(payload: ChatCompletionsRequest) -> ChatCompletionsResponse:
    return service.chat_completions(payload)
