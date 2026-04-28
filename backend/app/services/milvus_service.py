from __future__ import annotations

import logging
from threading import Lock

from pymilvus import DataType, MilvusClient

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_milvus_service: MilvusService | None = None


def get_milvus_service() -> MilvusService:
    global _milvus_service
    if _milvus_service is None:
        _milvus_service = MilvusService(get_settings().milvus_uri)
    return _milvus_service


def _collection_name(dim: int) -> str:
    return f"document_chunks_{dim}d"


class MilvusService:
    def __init__(self, uri: str) -> None:
        self._uri = uri
        self._lock = Lock()
        self._client: MilvusClient | None = None
        self._available: bool | None = None

    def _get_client(self) -> MilvusClient | None:
        if self._client is not None:
            return self._client
        if self._available is False:
            return None
        try:
            self._client = MilvusClient(uri=self._uri, timeout=2)
            self._available = True
            return self._client
        except Exception:
            self._available = False
            logger.warning("Milvus unavailable at %s, using lexical fallback", self._uri)
            return None

    def ensure_collection(self, dim: int) -> None:
        client = self._get_client()
        if client is None:
            return
        name = _collection_name(dim)
        with self._lock:
            if client.has_collection(name):
                return
            schema = self._client.create_schema(auto_id=False)
            schema.add_field("vector_id", DataType.VARCHAR, max_length=64, is_primary=True)
            schema.add_field("embedding", DataType.FLOAT_VECTOR, dim=dim)
            schema.add_field("document_id", DataType.VARCHAR, max_length=64)
            schema.add_field("embedding_model", DataType.VARCHAR, max_length=128, default_value="")
            schema.add_field("embedding_provider", DataType.VARCHAR, max_length=256, default_value="")
            schema.add_field("embedding_dim", DataType.INT64, default_value=0)

            client.create_collection(name, schema=schema)

            index_params = client.prepare_index_params()
            index_params.add_index(
                field_name="embedding",
                index_type="HNSW",
                metric_type="COSINE",
                params={"M": 16, "efConstruction": 200},
            )
            client.create_index(name, index_params=index_params)
            client.load_collection(name)
            logger.info("Milvus collection %s created with dim=%d", name, dim)

    def insert(
        self,
        *,
        dim: int,
        vectors: list[list[float]],
        vector_ids: list[str],
        document_ids: list[str],
        embedding_model: str,
        embedding_provider: str,
    ) -> None:
        if not vectors:
            return

        self.ensure_collection(dim)
        name = _collection_name(dim)
        client = self._get_client()
        if client is None:
            return []
        if not client.has_collection(name):
            return []

        client.load_collection(name)

        filter_parts = []
        if document_ids:
            quoted = ", ".join(f'"{did}"' for did in document_ids)
            filter_parts.append(f"document_id in [{quoted}]")
        if embedding_provider:
            filter_parts.append(f'embedding_provider == "{embedding_provider}"')
        if embedding_model:
            filter_parts.append(f'embedding_model == "{embedding_model}"')

        filter_expr = " and ".join(filter_parts) if filter_parts else None

        results = client.search(
            collection_name=name,
            data=[query_vector],
            anns_field="embedding",
            search_params={"metric_type": "COSINE", "params": {"ef": 100}},
            limit=top_k,
            filter=filter_expr,
            output_fields=["vector_id", "document_id"],
        )

        if not results or not results[0]:
            return []

        return [
            (hit["entity"]["vector_id"], hit["distance"])
            for hit in results[0]
        ]

    def delete_by_document(self, dim: int, document_id: str) -> None:
        client = self._get_client()
        if client is None:
            return
        name = _collection_name(dim)
        if not client.has_collection(name):
            return
        client.delete(name, filter=f'document_id == "{document_id}"')

    def delete_by_document_all(self, document_id: str) -> None:
        client = self._get_client()
        if client is None:
            return
        if not client.has_collection(name):
            return
        client.delete(name, filter=f'document_id == "{document_id}"')

    def delete_by_document_all(self, document_id: str) -> None:
        client = self._get_client()
        if client is None:
            return
        for name in client.list_collections():
            if not name.startswith("document_chunks_"):
                continue
            try:
                client.delete(name, filter=f'document_id == "{document_id}"')
            except Exception:
                pass

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
