from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.schemas.fake_model_api import ChatCompletionsRequest
from app.services.fake_model_api_service import FakeModelApiService


logger = logging.getLogger(__name__)
_UNSET = object()


class LlmService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.fake_service = FakeModelApiService()

    def complete(
        self,
        *,
        messages: list[dict[str, str]],
        model_name: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
        api_base: str | None | object = _UNSET,
        api_key: str | None | object = _UNSET,
    ) -> str:
        resolved_api_key = self._resolve_runtime_text(api_key, self.settings.llm_api_key)
        resolved_api_base = self._resolve_runtime_text(api_base, self.settings.llm_api_base)
        resolved_model_name = self._resolve_model_name(model_name, resolved_api_base)

        if resolved_api_key and resolved_api_base:
            try:
                return self._complete_with_openai_compatible(
                    messages=messages,
                    model_name=resolved_model_name,
                    api_base=resolved_api_base,
                    api_key=resolved_api_key,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except ServiceError:
                if not self.settings.llm_allow_fake_fallback:
                    raise
            except Exception as exc:
                if not self.settings.llm_allow_fake_fallback:
                    raise ServiceError(
                        status_code=502,
                        code="LLM_UPSTREAM_ERROR",
                        message=f"DeepSeek request failed: {exc}",
                    ) from exc

        if not self.settings.llm_allow_fake_fallback:
            raise ServiceError(
                status_code=503,
                code="LLM_SERVER_CONFIG_MISSING",
                message="Server-side DeepSeek credentials are not configured.",
            )

        return self._complete_with_fake_provider(
            messages=messages,
            model_name=resolved_model_name,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _resolve_runtime_text(self, value: str | None | object, default: str | None) -> str:
        if value is _UNSET:
            return (default or "").strip()
        return str(value or "").strip()

    def _complete_with_openai_compatible(
        self,
        *,
        messages: list[dict[str, str]],
        model_name: str,
        api_base: str,
        api_key: str,
        temperature: float | None,
        max_tokens: int | None,
    ) -> str:
        payload: dict[str, Any] = {
            "model": model_name,
            "messages": messages,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        endpoint = self._chat_endpoint(api_base)
        with httpx.Client(timeout=self.settings.llm_timeout_seconds) as client:
            response: httpx.Response | None = None
            max_retries = max(int(self.settings.llm_rate_limit_max_retries), 0)
            for attempt in range(max_retries + 1):
                response = client.post(endpoint, headers=headers, json=payload)
                if response.status_code < 400:
                    break
                if self._should_retry_response(response) and attempt < max_retries:
                    delay = self._retry_delay_seconds(response, attempt + 1)
                    logger.warning(
                        "LLM request hit rate limit (status=%s). Retrying in %.1fs (%s/%s).",
                        response.status_code,
                        delay,
                        attempt + 1,
                        max_retries,
                    )
                    time.sleep(delay)
                    continue
                raise ServiceError(
                    status_code=502,
                    code="LLM_UPSTREAM_ERROR",
                    message=f"DeepSeek request failed: {response.status_code} {response.text}",
                )

        if response is None:
            raise ServiceError(
                status_code=502,
                code="LLM_UPSTREAM_ERROR",
                message="DeepSeek request failed before any response was received.",
            )

        data = response.json()
        return self._extract_content(data)

    def _complete_with_fake_provider(
        self,
        *,
        messages: list[dict[str, str]],
        model_name: str,
        temperature: float | None,
        max_tokens: int | None,
    ) -> str:
        payload = ChatCompletionsRequest(
            model=model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        response = self.fake_service.chat_completions(payload)
        return response.choices[0].message.content

    def _resolve_model_name(self, model_name: str, api_base: str) -> str:
        normalized = (model_name or "").strip()
        api_base_lower = api_base.lower()
        
        # If no model name provided, use default based on API base
        if not normalized:
            if "anthropic" in api_base_lower or "claude" in api_base_lower:
                return "anthropic/claude-opus-4-7"
            return "fake-llm-v1"
        
        # For fully qualified model names (containing '/'), pass through as-is
        if "/" in normalized:
            return normalized
        
        # Handle short aliases for common models
        aliases = {
            "claude": "anthropic/claude-opus-4-7",
            "opus": "anthropic/claude-opus-4-7",
            "claude-opus": "anthropic/claude-opus-4-7",
            "claude-opus-4": "anthropic/claude-opus-4-7",
            "sonnet": "anthropic/claude-sonnet-4-20250514",
            "claude-sonnet": "anthropic/claude-sonnet-4-20250514",
        }
        return aliases.get(normalized.lower(), normalized)

    def _chat_endpoint(self, api_base: str) -> str:
        normalized = api_base.rstrip("/")
        if normalized.endswith("/chat/completions"):
            return normalized
        return f"{normalized}/chat/completions"

    def _should_retry_response(self, response: httpx.Response) -> bool:
        if response.status_code == 429:
            return True
        payload = (response.text or "").lower()
        return "rate limit" in payload or "tpm limit" in payload

    def _retry_delay_seconds(self, response: httpx.Response, attempt: int) -> float:
        retry_after_header = response.headers.get("Retry-After")
        retry_after_seconds = self._parse_retry_after(retry_after_header)
        if retry_after_seconds is not None:
            return retry_after_seconds

        base_delay = max(float(self.settings.llm_rate_limit_retry_delay_seconds), 0.1)
        max_delay = max(float(self.settings.llm_rate_limit_max_delay_seconds), base_delay)
        return min(max_delay, base_delay * (2 ** max(attempt - 1, 0)))

    def _parse_retry_after(self, value: str | None) -> float | None:
        normalized = str(value or "").strip()
        if not normalized:
            return None
        try:
            delay = float(normalized)
        except ValueError:
            return None
        return max(delay, 0.1)

    def _extract_content(self, data: Any) -> str:
        if not isinstance(data, dict):
            raise ServiceError(
                status_code=502,
                code="LLM_UPSTREAM_INVALID_RESPONSE",
                message="DeepSeek returned an invalid response payload.",
            )

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ServiceError(
                status_code=502,
                code="LLM_UPSTREAM_INVALID_RESPONSE",
                message="DeepSeek response does not contain choices.",
            )

        first = choices[0]
        if not isinstance(first, dict):
            raise ServiceError(
                status_code=502,
                code="LLM_UPSTREAM_INVALID_RESPONSE",
                message="DeepSeek response choice format is invalid.",
            )

        message = first.get("message")
        if not isinstance(message, dict):
            raise ServiceError(
                status_code=502,
                code="LLM_UPSTREAM_INVALID_RESPONSE",
                message="DeepSeek response does not contain a message.",
            )

        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts = [self._extract_text_part(item) for item in content]
            merged = "\n".join(part for part in parts if part)
            if merged:
                return merged

        reasoning = message.get("reasoning_content")
        if isinstance(reasoning, str) and reasoning.strip():
            return reasoning.strip()

        raise ServiceError(
            status_code=502,
            code="LLM_UPSTREAM_INVALID_RESPONSE",
            message="DeepSeek response does not contain text content.",
        )

    def _extract_text_part(self, item: Any) -> str:
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            if item.get("type") == "text" and isinstance(item.get("text"), str):
                return item["text"]
            text = item.get("content")
            if isinstance(text, str):
                return text
        return ""
