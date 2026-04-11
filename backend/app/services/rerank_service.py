from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.fake_model_api import RerankRequest
from app.services.fake_model_api_service import FakeModelApiService


_UNSET = object()


class RerankService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.fake_service = FakeModelApiService()

    def rerank(
        self,
        query: str,
        documents: list[str],
        model_name: str,
        top_n: int,
        *,
        api_base: str | None | object = _UNSET,
        api_key: str | None | object = _UNSET,
    ) -> list[dict[str, Any]]:
        if not documents:
            return []
        resolved_api_base = self._resolve_runtime_text(api_base, "")
        resolved_api_key = self._resolve_runtime_text(api_key, "")
        if resolved_api_base and resolved_api_key:
            return self._rerank_with_http_provider(
                query,
                documents,
                model_name,
                top_n,
                api_base=resolved_api_base,
                api_key=resolved_api_key,
            )
        if self._use_siliconflow():
            return self._rerank_with_siliconflow(query, documents, model_name, top_n)
        return self._rerank_with_fake_provider(query, documents, model_name, top_n)

    def _use_siliconflow(self) -> bool:
        return self.settings.rerank_provider.lower() == "siliconflow" and bool(self.settings.siliconflow_api_key)

    def _rerank_with_siliconflow(
        self,
        query: str,
        documents: list[str],
        model_name: str,
        top_n: int,
    ) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {
            "model": model_name,
            "query": query,
            "documents": documents,
            "top_n": top_n,
            "return_documents": True,
        }
        if "Qwen/Qwen3-Reranker" in model_name:
            payload["instruction"] = self.settings.default_rerank_instruction

        headers = {
            "Authorization": f"Bearer {self.settings.siliconflow_api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.settings.rerank_timeout_seconds) as client:
            response = client.post(
                f"{self.settings.siliconflow_api_base.rstrip('/')}/rerank",
                headers=headers,
                json=payload,
            )
        if response.status_code >= 400:
            raise RuntimeError(f"SiliconFlow rerank request failed: {response.status_code} {response.text}")

        data = response.json()
        results = data.get("results", [])
        if not isinstance(results, list):
            raise RuntimeError("SiliconFlow rerank response format is invalid.")
        normalized: list[dict[str, Any]] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            normalized.append(
                {
                    "index": int(item.get("index", 0)),
                    "relevance_score": float(item.get("relevance_score", 0.0)),
                    "document": self._coerce_document(item.get("document")),
                }
            )
        return normalized

    def _rerank_with_http_provider(
        self,
        query: str,
        documents: list[str],
        model_name: str,
        top_n: int,
        *,
        api_base: str,
        api_key: str,
    ) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {
            "model": model_name,
            "query": query,
            "documents": documents,
            "top_n": top_n,
            "return_documents": True,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=self.settings.rerank_timeout_seconds) as client:
            response = client.post(
                self._rerank_endpoint(api_base),
                headers=headers,
                json=payload,
            )
        if response.status_code >= 400:
            raise RuntimeError(f"Rerank request failed: {response.status_code} {response.text}")

        data = response.json()
        results = data.get("results", [])
        if not isinstance(results, list):
            raise RuntimeError("Rerank response format is invalid.")
        normalized: list[dict[str, Any]] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            normalized.append(
                {
                    "index": int(item.get("index", 0)),
                    "relevance_score": float(item.get("relevance_score", 0.0)),
                    "document": self._coerce_document(item.get("document")),
                }
            )
        return normalized

    def _rerank_with_fake_provider(
        self,
        query: str,
        documents: list[str],
        model_name: str,
        top_n: int,
    ) -> list[dict[str, Any]]:
        response = self.fake_service.rerank(
            RerankRequest(model=model_name, query=query, documents=documents, top_n=top_n)
        )
        return [
            {
                "index": item.index,
                "relevance_score": item.relevance_score,
                "document": item.document.text,
            }
            for item in response.results
        ]

    def _coerce_document(self, document: object) -> str:
        if isinstance(document, str):
            return document
        if isinstance(document, dict):
            text = document.get("text")
            if isinstance(text, str):
                return text
        return ""

    def _rerank_endpoint(self, api_base: str) -> str:
        normalized = api_base.rstrip("/")
        if normalized.endswith("/rerank"):
            return normalized
        return f"{normalized}/rerank"

    def _resolve_runtime_text(self, value: str | None | object, default: str | None) -> str:
        if value is _UNSET:
            return (default or "").strip()
        return str(value or "").strip()
