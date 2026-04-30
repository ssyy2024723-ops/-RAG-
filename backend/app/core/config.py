from __future__ import annotations

from functools import lru_cache
from math import isfinite
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="EKG_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Enterprise Knowledge Graph Backend"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./storage/app.db"
    storage_root: str = "./storage"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://127.0.0.1:3000", "http://localhost:3000"]
    )
    default_collection: str = "global"
    default_llm_model: str = "anthropic/claude-opus-4-7"
    llm_api_base: str = "https://api.example.com/v1"
    llm_api_key: str | None = None
    llm_allow_fake_fallback: bool = True
    default_embedding_model: str = "BAAI/bge-m3"
    default_rerank_model: str = "Qwen/Qwen3-Reranker-8B"
    default_parser: str = "docling"
    default_top_k: int = 5
    max_upload_size_mb: int = 50
    llm_timeout_seconds: int = 120
    llm_rate_limit_max_retries: int = 4
    llm_rate_limit_retry_delay_seconds: float = 3.0
    llm_rate_limit_max_delay_seconds: float = 30.0
    processing_job_timeout_seconds: int = 600
    lightrag_llm_max_async: int = 8
    lightrag_embedding_batch_num: int = 64
    embedding_provider: str = "fake"
    rerank_provider: str = "fake"
    siliconflow_api_base: str = "https://api.example.com/v1"
    siliconflow_api_key: str | None = None
    embedding_batch_size: int = 64
    embedding_timeout_seconds: int = 60
    rerank_timeout_seconds: int = 60
    default_rerank_instruction: str = "Please rerank the documents based on the query."
    auth_admin_username: str = "admin"
    auth_admin_password: str = "CHANGE_ME_ADMIN_PASSWORD"
    auth_token_ttl_hours: int = 12
    milvus_uri: str = "http://localhost:19530"
    agent_checkpoint_path: str = "./storage/checkpoints.db"
    agent_checkpoint_max_age_hours: int = 168

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator(
        "llm_rate_limit_max_retries",
        "llm_timeout_seconds",
        "processing_job_timeout_seconds",
        "lightrag_llm_max_async",
        "lightrag_embedding_batch_num",
        "embedding_batch_size",
        "embedding_timeout_seconds",
        "rerank_timeout_seconds",
        mode="before",
    )
    @classmethod
    def normalize_positive_integers(cls, value: object) -> object:
        if value is None or value == "":
            return value
        return max(int(value), 1)

    @field_validator(
        "llm_rate_limit_retry_delay_seconds",
        "llm_rate_limit_max_delay_seconds",
        mode="before",
    )
    @classmethod
    def normalize_positive_floats(cls, value: object) -> object:
        if value is None or value == "":
            return value
        numeric = float(value)
        if not isfinite(numeric):
            raise ValueError("Delay values must be finite numbers.")
        return max(numeric, 0.1)

    @property
    def storage_root_path(self) -> Path:
        path = Path(self.storage_root)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        return path.resolve()

    @property
    def raw_upload_path(self) -> Path:
        return self.storage_root_path / "uploads" / "raw"

    @property
    def parsed_upload_path(self) -> Path:
        return self.storage_root_path / "uploads" / "parsed"

    @property
    def temp_upload_path(self) -> Path:
        return self.storage_root_path / "uploads" / "temp"


@lru_cache
def get_settings() -> Settings:
    return Settings()
