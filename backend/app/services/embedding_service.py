from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.fake_model_api import EmbeddingsRequest
from app.services.fake_model_api_service import FakeModelApiService


_UNSET = object()


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.fake_service = FakeModelApiService()

    def embed_texts(
        self,
        texts: list[str],
        model_name: str,
        batch_size_override: int | None = None,
        api_base: str | None | object = _UNSET,
        api_key: str | None | object = _UNSET,
    ) -> list[list[float]]:
        normalized_texts = [text.strip() for text in texts]
        if not normalized_texts:
            return []

        resolved_api_base = self._resolve_runtime_text(api_base, "")
        resolved_api_key = self._resolve_runtime_text(api_key, "")

        if resolved_api_base and resolved_api_key:
            return self._embed_with_http_provider(
                normalized_texts,
                model_name,
                api_base=resolved_api_base,
                api_key=resolved_api_key,
                batch_size_override=batch_size_override,
            )

        if self._use_siliconflow():
            return self._embed_with_siliconflow(
                normalized_texts,
                model_name,
                batch_size_override=batch_size_override,
            )
        return self._embed_with_fake_provider(normalized_texts, model_name)

    def embed_query(
        self,
        text: str,
        model_name: str,
        batch_size_override: int | None = None,
        api_base: str | None | object = _UNSET,
        api_key: str | None | object = _UNSET,
    ) -> list[float]:
        vectors = self.embed_texts(
            [text],
            model_name,
            batch_size_override=batch_size_override,
            api_base=api_base,
            api_key=api_key,
        )
        return vectors[0] if vectors else []

    def _use_siliconflow(self) -> bool:
        return self.settings.embedding_provider.lower() == "siliconflow" and bool(self.settings.siliconflow_api_key)

    def _embed_with_siliconflow(
        self,
        texts: list[str],
        model_name: str,
        batch_size_override: int | None = None,
    ) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {self.settings.siliconflow_api_key}",
            "Content-Type": "application/json",
        }
        endpoint = f"{self.settings.siliconflow_api_base.rstrip('/')}/embeddings"
        vectors: list[list[float]] = []
        batch_size = max(1, int(batch_size_override or self.settings.embedding_batch_size))

        with httpx.Client(timeout=self.settings.embedding_timeout_seconds) as client:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                payload = {
                    "model": model_name,
                    "input": batch if len(batch) > 1 else batch[0],
                    "encoding_format": "float",
                }
                response = client.post(
                    endpoint,
                    headers=headers,
                    json=payload,
                )
                if response.status_code >= 400:
                    raise RuntimeError(
                        "SiliconFlow embeddings request failed: "
                        f"{response.status_code} {response.text}"
                    )

                data = response.json()
                items = data.get("data", [])
                if not isinstance(items, list):
                    raise RuntimeError("SiliconFlow embeddings response format is invalid.")
                vectors.extend(self._coerce_embedding(item) for item in items)

        return vectors

    def _embed_with_http_provider(
        self,
        texts: list[str],
        model_name: str,
        *,
        api_base: str,
        api_key: str,
        batch_size_override: int | None = None,
    ) -> list[list[float]]:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        endpoint = self._embeddings_endpoint(api_base)
        vectors: list[list[float]] = []
        batch_size = max(1, int(batch_size_override or self.settings.embedding_batch_size))

        with httpx.Client(timeout=self.settings.embedding_timeout_seconds) as client:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                payload = {
                    "model": model_name,
                    "input": batch if len(batch) > 1 else batch[0],
                    "encoding_format": "float",
                }
                response = client.post(endpoint, headers=headers, json=payload)
                if response.status_code >= 400:
                    raise RuntimeError(
                        "Embedding request failed: "
                        f"{response.status_code} {response.text}"
                    )
                data = response.json()
                items = data.get("data", [])
                if not isinstance(items, list):
                    raise RuntimeError("Embedding response format is invalid.")
                vectors.extend(self._coerce_embedding(item) for item in items)
        return vectors

    def _embed_with_fake_provider(self, texts: list[str], model_name: str) -> list[list[float]]:
        response = self.fake_service.embeddings(EmbeddingsRequest(model=model_name, input=texts))
        return [item.embedding for item in response.data]

    def resolve_provider_name(self, *, api_base: str | None = None, api_key: str | None = None) -> str:
        normalized_api_base = str(api_base or "").strip().rstrip("/").lower()
        normalized_api_key = str(api_key or "").strip()
        if normalized_api_base and normalized_api_key:
            return f"http:{normalized_api_base}"
        if self._use_siliconflow():
            return f"siliconflow:{self.settings.siliconflow_api_base.rstrip('/').lower()}"
        return "fake"

    def _embeddings_endpoint(self, api_base: str) -> str:
        normalized = api_base.rstrip("/")
        if normalized.endswith("/embeddings"):
            return normalized
        return f"{normalized}/embeddings"

    def _resolve_runtime_text(self, value: str | None | object, default: str | None) -> str:
        if value is _UNSET:
            return (default or "").strip()
        return str(value or "").strip()

    def _coerce_embedding(self, item: Any) -> list[float]:
        if not isinstance(item, dict):
            raise RuntimeError("Embedding item format is invalid.")
        embedding = item.get("embedding")
        if not isinstance(embedding, list):
            raise RuntimeError("Embedding vector is missing from response.")
        return [float(value) for value in embedding]


def merge_embedding_into_metadata(metadata_json: str | None, embedding: list[float], provider: str) -> str:
    metadata: dict[str, Any] = {}
    if metadata_json:
        try:
            loaded = json.loads(metadata_json)
            if isinstance(loaded, dict):
                metadata = loaded
        except json.JSONDecodeError:
            metadata = {}
    metadata["embedding"] = embedding
    metadata["embedding_dim"] = len(embedding)
    metadata["embedding_provider"] = provider
    return json.dumps(metadata, ensure_ascii=False)
