from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

TEST_DB_PATH = BACKEND_ROOT / "storage" / "test.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ.setdefault("EKG_DATABASE_URL", f"sqlite:///{TEST_DB_PATH.as_posix()}")
os.environ.setdefault("EKG_STORAGE_ROOT", str(BACKEND_ROOT / "storage"))
os.environ["EKG_EMBEDDING_PROVIDER"] = "fake"
os.environ["EKG_RERANK_PROVIDER"] = "fake"
os.environ["EKG_SILICONFLOW_API_KEY"] = ""
os.environ["EKG_LLM_API_BASE"] = "https://api.deepseek.com/v1"
os.environ["EKG_LLM_API_KEY"] = ""
os.environ["EKG_LLM_ALLOW_FAKE_FALLBACK"] = "true"
os.environ["EKG_AUTH_ADMIN_USERNAME"] = "admin"
os.environ["EKG_AUTH_ADMIN_PASSWORD"] = "admin123!"
os.environ["EKG_PROCESSING_JOB_TIMEOUT_SECONDS"] = "60"

from app.core.config import get_settings  # noqa: E402
from app.core.database import SessionLocal  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repositories.document_repository import DocumentRepository  # noqa: E402
from app.services.lightrag_service import _LIGHTRAG_ASYNC_LOOP_RUNNER  # noqa: E402
from app.services.processing_service import ProcessingService  # noqa: E402


get_settings.cache_clear()

alembic_config = Config(str(BACKEND_ROOT / "alembic.ini"))
alembic_config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
alembic_config.set_main_option("sqlalchemy.url", os.environ["EKG_DATABASE_URL"])
command.upgrade(alembic_config, "head")

app = create_app()


def auth_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": username,
            "password": password,
        },
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def wait_for_job(
    client: TestClient,
    job_id: str,
    *,
    headers: dict[str, str] | None = None,
    terminal_states: set[str] | None = None,
    timeout_seconds: float = 5.0,
) -> dict[str, object]:
    states = terminal_states or {"ready", "failed", "cancelled"}
    deadline = time.time() + timeout_seconds
    last_payload: dict[str, object] | None = None

    while time.time() < deadline:
        response = client.get(f"/api/v1/documents/jobs/{job_id}", headers=headers)
        assert response.status_code == 200
        last_payload = response.json()
        if last_payload["status"] in states:
            return last_payload
        time.sleep(0.05)

    raise AssertionError(f"Timed out waiting for job {job_id}. Last payload: {last_payload}")


def test_auth_login_and_me() -> None:
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login",
            json={
                "username": "admin",
                "password": "admin123!",
            },
        )
        assert login.status_code == 200
        payload = login.json()
        assert payload["token_type"] == "bearer"
        assert payload["user"]["role"] == "admin"

        me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {payload['access_token']}"},
        )
        assert me.status_code == 200
        assert me.json()["user"]["username"] == "admin"

        member_login = client.post(
            "/api/v1/auth/login",
            json={
                "username": "member",
                "password": "member123!",
            },
        )
        assert member_login.status_code == 401
        assert member_login.json()["detail"]["code"] == "AUTH_INVALID_CREDENTIALS"


def test_settings_endpoint_requires_admin() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/settings/models")
        assert response.status_code == 200
        data = response.json()
        assert data["llm_model"] == "anthropic/claude-opus-4-7"
        assert data["llm_api_base"] == "https://api.deepseek.com/v1"
        assert data["llm_api_key"] is None
        assert data["embedding_model"] == "BAAI/bge-m3"
        assert data["embedding_api_key"] is None
        assert data["retrieval_document_count"] == 10
        assert data["top_k_chunks"] == 5
        assert data["rerank_top_n"] == 20
        assert data["chunk_size"] == 1200
        assert data["chunk_overlap"] == 120
        assert data["chunk_unit"] == "characters"
        assert data["embedding_dimension"] == "auto"
        assert data["processing_timeout_seconds"] == 60
        assert data["lightrag_llm_max_async"] == 8
        assert data["lightrag_embedding_batch_num"] == 64
        assert data["embedding_batch_size"] == 64
        assert data["lightrag_query_mode"] == "hybrid"
        assert data["graph_node_limit"] == 12
        assert data["graph_focus_depth"] == 1

        unauthorized = client.put(
            "/api/v1/settings/models",
            json={
                "llm_model": "anthropic/claude-opus-4-7",
                "llm_api_base": "https://api.deepseek.com/v1",
                "llm_api_key": "secret-llm",
                "embedding_model": "BAAI/bge-m3",
                "embedding_api_base": "",
                "embedding_api_key": None,
                "rerank_model": "Qwen/Qwen3-Reranker-8B",
                "rerank_api_base": "",
                "rerank_api_key": None,
                "parser": "basic",
                "retrieval_document_count": 12,
                "top_k_chunks": 4,
                "rerank_top_n": 12,
                "use_rerank": True,
                "include_sources": True,
                "retrieval_mode": "hybrid",
                "lightrag_query_mode": "hybrid",
                "chunk_size": 640,
                "chunk_overlap": 96,
                "chunk_unit": "characters",
                "embedding_dimension": "auto",
                "processing_timeout_seconds": 900,
                "lightrag_llm_max_async": 8,
                "lightrag_embedding_batch_num": 64,
                "embedding_batch_size": 64,
            },
        )
        assert unauthorized.status_code == 401
        assert unauthorized.json()["detail"]["code"] == "AUTH_REQUIRED"


def test_admin_settings_include_model_connection_fields_and_public_get_redacts_keys() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        updated = client.put(
            "/api/v1/settings/models",
            headers=admin_headers,
            json={
                "llm_model": "anthropic/claude-opus-4-7",
                "llm_api_base": "https://llm.example.com/v1",
                "llm_api_key": "llm-secret",
                "embedding_model": "bge-m3-custom",
                "embedding_api_base": "https://embed.example.com/v1",
                "embedding_api_key": "embed-secret",
                "rerank_model": "rerank-v2",
                "rerank_api_base": "https://rerank.example.com/v1",
                "rerank_api_key": "rerank-secret",
                "parser": "basic",
                "retrieval_document_count": 10,
                "top_k_chunks": 5,
                "rerank_top_n": 20,
                "use_rerank": True,
                "include_sources": True,
                "retrieval_mode": "hybrid",
                "lightrag_query_mode": "hybrid",
                "chunk_size": 1200,
                "chunk_overlap": 120,
                "chunk_unit": "characters",
                "embedding_dimension": "auto",
                "processing_timeout_seconds": 120,
                "lightrag_llm_max_async": 8,
                "lightrag_embedding_batch_num": 64,
                "embedding_batch_size": 64,
                "graph_node_limit": 12,
                "graph_focus_depth": 1,
            },
        )
        assert updated.status_code == 200
        payload = updated.json()
        assert payload["llm_api_key"] == "llm-secret"
        assert payload["embedding_api_key"] == "embed-secret"
        assert payload["rerank_api_key"] == "rerank-secret"

        public_read = client.get("/api/v1/settings/models")
        assert public_read.status_code == 200
        public_payload = public_read.json()
        assert public_payload["llm_api_base"] == "https://llm.example.com/v1"
        assert public_payload["llm_api_key"] is None
        assert public_payload["embedding_api_key"] is None
        assert public_payload["rerank_api_key"] is None

        admin_read = client.get("/api/v1/settings/models", headers=admin_headers)
        assert admin_read.status_code == 200
        admin_payload = admin_read.json()
        assert admin_payload["llm_api_key"] == "llm-secret"
        assert admin_payload["embedding_api_key"] == "embed-secret"
        assert admin_payload["rerank_api_key"] == "rerank-secret"


def test_fake_model_api_endpoints() -> None:
    with TestClient(app) as client:
        models = client.get("/v1/models")
        assert models.status_code == 200
        model_ids = [item["id"] for item in models.json()["data"]]
        assert "BAAI/bge-m3" in model_ids
        assert "Qwen/Qwen3-Reranker-8B" in model_ids
        assert "fake-embedding-v1" in model_ids
        assert "fake-rerank-v1" in model_ids

        embeddings = client.post(
            "/v1/embeddings",
            json={"model": "fake-embedding-v1", "input": ["alpha beta", "knowledge graph"]},
        )
        assert embeddings.status_code == 200
        embeddings_data = embeddings.json()
        assert embeddings_data["model"] == "fake-embedding-v1"
        assert len(embeddings_data["data"]) == 2
        assert len(embeddings_data["data"][0]["embedding"]) == 16

        rerank = client.post(
            "/v1/rerank",
            json={
                "model": "fake-rerank-v1",
                "query": "enterprise graph",
                "documents": ["enterprise knowledge graph", "weather report"],
                "top_n": 1,
            },
        )
        assert rerank.status_code == 200
        rerank_data = rerank.json()
        assert rerank_data["model"] == "fake-rerank-v1"
        assert len(rerank_data["results"]) == 1
        assert rerank_data["results"][0]["index"] == 0

        chat = client.post(
            "/v1/chat/completions",
            json={
                "model": "fake-llm-v1",
                "messages": [
                    {"role": "system", "content": "You are a test assistant."},
                    {"role": "user", "content": "Explain the fake api."},
                ],
            },
        )
        assert chat.status_code == 200
        chat_data = chat.json()
        assert chat_data["model"] == "fake-llm-v1"
        assert "Fake model response" in chat_data["choices"][0]["message"]["content"]


def test_settings_endpoint_supports_lightrag_query_mode() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        update = client.put(
            "/api/v1/settings/models",
            headers=admin_headers,
            json={
                "llm_model": "anthropic/claude-opus-4-7",
                "embedding_model": "BAAI/bge-m3",
                "rerank_model": "Qwen/Qwen3-Reranker-8B",
                "parser": "basic",
                "retrieval_document_count": 8,
                "top_k_chunks": 4,
                "rerank_top_n": 12,
                "use_rerank": True,
                "include_sources": True,
                "retrieval_mode": "hybrid",
                "lightrag_query_mode": "global",
                "chunk_size": 640,
                "chunk_overlap": 96,
                "chunk_unit": "characters",
                "embedding_dimension": "auto",
                "processing_timeout_seconds": 900,
                "lightrag_llm_max_async": 12,
                "lightrag_embedding_batch_num": 48,
                "embedding_batch_size": 40,
                "graph_node_limit": 10,
                "graph_focus_depth": 1,
            },
        )
        assert update.status_code == 200
        assert update.json()["lightrag_query_mode"] == "global"
        assert update.json()["lightrag_llm_max_async"] == 12
        assert update.json()["lightrag_embedding_batch_num"] == 48
        assert update.json()["embedding_batch_size"] == 40

        fetched = client.get("/api/v1/settings/models")
        assert fetched.status_code == 200
        assert fetched.json()["lightrag_query_mode"] == "global"
        assert fetched.json()["lightrag_llm_max_async"] == 12
        assert fetched.json()["lightrag_embedding_batch_num"] == 48
        assert fetched.json()["embedding_batch_size"] == 40


def test_document_flow_and_chat() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        settings_response = client.put(
            "/api/v1/settings/models",
            headers=admin_headers,
            json={
                "llm_model": "anthropic/claude-opus-4-7",
                "embedding_model": "BAAI/bge-m3",
                "rerank_model": "Qwen/Qwen3-Reranker-8B",
                "parser": "basic",
                "retrieval_document_count": 6,
                "top_k_chunks": 4,
                "rerank_top_n": 12,
                "use_rerank": True,
                "include_sources": True,
                "retrieval_mode": "hybrid",
                "chunk_size": 420,
                "chunk_overlap": 60,
                "chunk_unit": "characters",
                "embedding_dimension": "auto",
                "processing_timeout_seconds": 180,
                "lightrag_llm_max_async": 8,
                "lightrag_embedding_batch_num": 64,
                "embedding_batch_size": 64,
            },
        )
        assert settings_response.status_code == 200

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("sample.txt", b"OpenAI builds enterprise knowledge graph backends.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        payload = upload.json()
        document_id = payload["id"] if isinstance(payload, dict) else payload[0]["id"]

        process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert process.status_code == 200
        process_data = process.json()
        assert process_data["status"] == "queued"
        assert process_data["progress_percent"] == 0
        assert process_data["progress_message"] == "Waiting in processing queue."
        assert process_data["applied_settings"]["embedding_model"] == "BAAI/bge-m3"
        assert process_data["applied_settings"]["rerank_model"] == "Qwen/Qwen3-Reranker-8B"
        assert process_data["applied_settings"]["retrieval_document_count"] == 6
        assert process_data["applied_settings"]["top_k_chunks"] == 4
        assert process_data["applied_settings"]["rerank_top_n"] == 12
        assert process_data["applied_settings"]["chunk_size"] == 420
        assert process_data["applied_settings"]["chunk_overlap"] == 60
        assert process_data["applied_settings"]["embedding_dimension"] == "auto"
        assert process_data["applied_settings"]["processing_timeout_seconds"] == 180
        assert process_data["applied_settings"]["lightrag_llm_max_async"] == 8
        assert process_data["applied_settings"]["lightrag_embedding_batch_num"] == 64
        assert process_data["applied_settings"]["embedding_batch_size"] == 64

        job = wait_for_job(client, process_data["job_id"], headers=admin_headers)
        assert job["status"] == "ready"
        assert job["progress_percent"] == 100
        assert job["progress_message"] == "Processing complete."
        assert job["started_at"] is not None
        assert job["finished_at"] is not None
        assert job["applied_settings"]["chunk_size"] == 420
        assert job["applied_settings"]["chunk_overlap"] == 60
        assert job["applied_settings"]["processing_timeout_seconds"] == 180
        assert job["applied_settings"]["lightrag_llm_max_async"] == 8
        assert job["applied_settings"]["lightrag_embedding_batch_num"] == 64
        assert job["applied_settings"]["embedding_batch_size"] == 64

        documents = client.get(
            "/api/v1/documents?collection=private&status=ready&name=sample",
            headers=admin_headers,
        )
        assert documents.status_code == 200
        items = documents.json()["items"]
        assert any(item["id"] == document_id for item in items)
        target = next(item for item in items if item["id"] == document_id)
        assert "collection" not in target
        assert target["latest_job"]["status"] == "ready"
        assert target["progress_percent"] == 100
        assert target["progress_message"] == "Processing complete."
        assert target["latest_job"]["progress_percent"] == 100
        assert target["failure_reason"] is None

        jobs = client.get(f"/api/v1/documents/{document_id}/jobs", headers=admin_headers)
        assert jobs.status_code == 200
        assert jobs.json()["items"][0]["id"] == process_data["job_id"]

        chat = client.post(
            "/api/v1/chat",
            headers=admin_headers,
            json={
                "question": "OpenAI builds what?",
                "top_k_chunks": 3,
                "rerank_top_n": 6,
                "use_rerank": True,
                "include_sources": True,
                "embedding_model": "all-MiniLM-L6-v2",
                "rerank_model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
                "selected_documents": [document_id],
                "collection": "private",
            },
        )
        assert chat.status_code == 409
        assert chat.json()["detail"]["code"] == "DOCUMENT_REPROCESS_REQUIRED"

        chat_using_server_settings = client.post(
            "/api/v1/chat",
            headers=admin_headers,
            json={
                "question": "OpenAI builds what?",
                "selected_documents": [document_id],
                "collection": "private",
            },
        )
        assert chat_using_server_settings.status_code == 200
        fallback_data = chat_using_server_settings.json()
        assert "OpenAI builds enterprise knowledge graph backends" in fallback_data["answer"]
        assert "Retrieved context:" not in fallback_data["answer"]
        assert isinstance(fallback_data["sources"], list)
        assert fallback_data["applied_settings"]["embedding_model"] == "BAAI/bge-m3"
        assert fallback_data["applied_settings"]["rerank_model"] == "Qwen/Qwen3-Reranker-8B"
        assert fallback_data["applied_settings"]["retrieval_document_count"] == 6
        assert fallback_data["applied_settings"]["top_k_chunks"] == 4
        assert fallback_data["applied_settings"]["rerank_top_n"] == 12


def test_guest_chat_uses_global_documents_for_read_only_rag() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        private_upload = client.post(
            "/api/v1/documents/upload",
            files={
                "files": (
                    "legacy-private.txt",
                    b"Legacy private collection doc is now globally searchable.",
                    "text/plain",
                )
            },
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert private_upload.status_code == 200
        private_document_id = private_upload.json()["id"]

        private_process = client.post(
            f"/api/v1/documents/{private_document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert private_process.status_code == 200
        wait_for_job(client, private_process.json()["job_id"], headers=admin_headers)

        public_upload = client.post(
            "/api/v1/documents/upload",
            files={
                "files": (
                    "legacy-public.txt",
                    b"Legacy public collection doc is also globally searchable.",
                    "text/plain",
                )
            },
            data={"indexing_type": "rag", "parser": "basic", "collection": "public"},
            headers=admin_headers,
        )
        assert public_upload.status_code == 200
        public_document_id = public_upload.json()["id"]

        public_process = client.post(
            f"/api/v1/documents/{public_document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert public_process.status_code == 200
        wait_for_job(client, public_process.json()["job_id"], headers=admin_headers)

        guest_documents = client.get("/api/v1/documents")
        assert guest_documents.status_code == 200
        guest_ids = {item["id"] for item in guest_documents.json()["items"]}
        assert public_document_id in guest_ids
        assert private_document_id in guest_ids

        response = client.post(
            "/api/v1/chat",
            json={
                "question": "What does the legacy private document say?",
                "selected_documents": [private_document_id],
                "collection": "public",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "Legacy private collection doc is now globally searchable" in data["answer"]
        assert len(data["sources"]) >= 1
        assert any(item["document"] == "legacy-private.txt" for item in data["sources"])

        broad_response = client.post(
            "/api/v1/chat",
            json={
                "question": "What does the legacy public document say?",
                "collection": "private",
            },
        )
        assert broad_response.status_code == 200
        broad_data = broad_response.json()
        assert "Legacy public collection doc is also globally searchable" in broad_data["answer"]
        assert len(broad_data["sources"]) >= 1
        assert any(item["document"] == "legacy-public.txt" for item in broad_data["sources"])

        private_response = client.post(
            "/api/v1/chat",
            json={
                "question": "Can a guest still read the legacy private document?",
                "selected_documents": [private_document_id],
                "collection": "private",
            },
        )
        assert private_response.status_code == 200
        private_data = private_response.json()
        assert "Legacy private collection doc is now globally searchable" in private_data["answer"]
        assert len(private_data["sources"]) >= 1
        assert any(item["document"] == "legacy-private.txt" for item in private_data["sources"])


def test_chat_filters_selected_documents_by_indexing_type() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("mode-check.txt", b"RAG specific enterprise context.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        document_id = upload.json()["id"]

        process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert process.status_code == 200
        wait_for_job(client, process.json()["job_id"], headers=admin_headers)

        mismatch = client.post(
            "/api/v1/chat",
            headers=admin_headers,
            json={
                "question": "Will this be filtered out?",
                "selected_documents": [document_id],
                "collection": "private",
                "indexing_type": "lightrag",
            },
        )
        assert mismatch.status_code == 200
        assert mismatch.json()["answer"] == "No relevant document chunks were found for this question."


def test_lightrag_graph_endpoints_are_document_scoped_and_chat_returns_focus_entity(monkeypatch) -> None:
    from app.models.document import DocumentChunk
    from app.models.kg import KgEntity, KgRelation
    from app.services.lightrag_service import LightRagChunkHit, LightRagIndexSnapshot

    def fake_index_document(
        self,
        *,
        document,
        content,
        effective_settings,
        progress_callback=None,
    ):
        del self, content, effective_settings, progress_callback
        chunk_id = f"chunk-{document.id}"
        if document.name == "novel-a.txt":
            alice_id = f"ent-{document.id}-alice"
            bob_id = f"ent-{document.id}-bob"
            return LightRagIndexSnapshot(
                chunks=[
                    DocumentChunk(
                        id=chunk_id,
                        document_id=document.id,
                        chunk_index=0,
                        content="Alice Monroe trusted Bob Carter and spoke with Carol Stone.",
                        token_count=12,
                        page_no=None,
                        indexing_type="lightrag",
                        metadata_json="{}",
                        vector_id=f"vec-{document.id}-0",
                    )
                ],
                entities=[
                    KgEntity(
                        id=alice_id,
                        document_id=document.id,
                        name="Alice Monroe",
                        entity_type="person",
                        mention_count=3,
                        chunk_count=1,
                        chapter_coverage=1.0,
                        is_primary=True,
                        source_chunk_id=chunk_id,
                        score=10.0,
                    ),
                    KgEntity(
                        id=bob_id,
                        document_id=document.id,
                        name="Bob Carter",
                        entity_type="person",
                        mention_count=2,
                        chunk_count=1,
                        chapter_coverage=1.0,
                        is_primary=False,
                        source_chunk_id=chunk_id,
                        score=7.0,
                    ),
                ],
                relations=[
                    KgRelation(
                        id=f"rel-{document.id}-ab",
                        document_id=document.id,
                        source_entity_id=alice_id,
                        target_entity_id=bob_id,
                        relation_type="friendship",
                        description="Alice Monroe and Bob Carter trust each other.",
                        evidence_text="Alice Monroe trusted Bob Carter.",
                        evidence_count=1,
                        source_chunk_id=chunk_id,
                        score=8.0,
                    )
                ],
            )

        eleanor_id = f"ent-{document.id}-eleanor"
        victor_id = f"ent-{document.id}-victor"
        return LightRagIndexSnapshot(
            chunks=[
                DocumentChunk(
                    id=chunk_id,
                    document_id=document.id,
                    chunk_index=0,
                    content="Eleanor Harper worked with Victor Chen in Metro City.",
                    token_count=11,
                    page_no=None,
                    indexing_type="lightrag",
                    metadata_json="{}",
                    vector_id=f"vec-{document.id}-0",
                )
            ],
            entities=[
                KgEntity(
                    id=eleanor_id,
                    document_id=document.id,
                    name="Eleanor Harper",
                    entity_type="person",
                    mention_count=3,
                    chunk_count=1,
                    chapter_coverage=1.0,
                    is_primary=True,
                    source_chunk_id=chunk_id,
                    score=9.0,
                ),
                KgEntity(
                    id=victor_id,
                    document_id=document.id,
                    name="Victor Chen",
                    entity_type="person",
                    mention_count=2,
                    chunk_count=1,
                    chapter_coverage=1.0,
                    is_primary=False,
                    source_chunk_id=chunk_id,
                    score=7.0,
                ),
            ],
            relations=[
                KgRelation(
                    id=f"rel-{document.id}-ev",
                    document_id=document.id,
                    source_entity_id=eleanor_id,
                    target_entity_id=victor_id,
                    relation_type="colleague",
                    description="Eleanor Harper works with Victor Chen.",
                    evidence_text="Eleanor Harper worked with Victor Chen.",
                    evidence_count=1,
                    source_chunk_id=chunk_id,
                    score=6.0,
                )
            ],
        )

    monkeypatch.setattr(
        "app.services.processing_service.LightRagService.can_use_real_lightrag",
        lambda self, effective_settings=None: True,
    )
    monkeypatch.setattr("app.services.processing_service.LightRagService.index_document", fake_index_document)
    monkeypatch.setattr(
        "app.services.chat_service.LightRagService.can_use_real_lightrag",
        lambda self, effective_settings=None: True,
    )
    monkeypatch.setattr(
        "app.services.chat_service.LightRagService.query_documents",
        lambda self, *, question, documents, effective_settings, query_mode: [
            LightRagChunkHit(
                chunk_id=f"chunk-{documents[0].id}",
                document_id=documents[0].id,
                document_name=documents[0].name,
                content="Alice Monroe trusted Bob Carter.",
                score=0.95,
            )
        ],
    )

    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        settings_response = client.put(
            "/api/v1/settings/models",
            headers=admin_headers,
            json={
                "llm_model": "anthropic/claude-opus-4-7",
                "embedding_model": "BAAI/bge-m3",
                "rerank_model": "Qwen/Qwen3-Reranker-8B",
                "parser": "basic",
                "retrieval_document_count": 6,
                "top_k_chunks": 4,
                "rerank_top_n": 12,
                "use_rerank": True,
                "include_sources": True,
                "retrieval_mode": "lightrag",
                "chunk_size": 420,
                "chunk_overlap": 60,
                "chunk_unit": "characters",
                "embedding_dimension": "auto",
                "processing_timeout_seconds": 180,
                "lightrag_llm_max_async": 8,
                "lightrag_embedding_batch_num": 64,
                "embedding_batch_size": 64,
                "graph_node_limit": 8,
                "graph_focus_depth": 1,
            },
        )
        assert settings_response.status_code == 200

        def upload_and_process(filename: str, content: str) -> str:
            upload = client.post(
                "/api/v1/documents/upload",
                files={"files": (filename, content.encode("utf-8"), "text/plain")},
                data={"indexing_type": "lightrag", "parser": "basic", "collection": "private"},
                headers=admin_headers,
            )
            assert upload.status_code == 200
            document_id = upload.json()["id"]

            process = client.post(
                f"/api/v1/documents/{document_id}/process?indexing_type=lightrag",
                headers=admin_headers,
            )
            assert process.status_code == 200
            job = wait_for_job(client, process.json()["job_id"], headers=admin_headers)
            assert job["status"] == "ready"
            return document_id

        document_a = upload_and_process(
            "novel-a.txt",
            "Alice Monroe met Bob Carter in Harbor Town. Alice Monroe trusted Bob Carter. Alice Monroe spoke with Carol Stone. Bob Carter argued with Carol Stone.",
        )
        document_b = upload_and_process(
            "novel-b.txt",
            "Eleanor Harper worked with Victor Chen in Metro City. Eleanor Harper thanked Victor Chen. Eleanor Harper called Victor Chen again.",
        )

        search_filtered = client.get(
            "/api/v1/kg/search",
            params={"q": "Harper", "document_id": document_a, "limit": 10},
        )
        assert search_filtered.status_code == 200
        assert search_filtered.json()["document_id"] == document_a
        assert search_filtered.json()["items"] == []

        search_target = client.get(
            "/api/v1/kg/search",
            params={"q": "Harper", "document_id": document_b, "limit": 10},
        )
        assert search_target.status_code == 200
        assert search_target.json()["document_id"] == document_b
        assert all(item["document_id"] == document_b for item in search_target.json()["items"])
        graph_response = client.get(
            "/api/v1/kg/graph",
            params={"document_id": document_a, "limit": 8, "hops": 1},
        )
        assert graph_response.status_code == 200
        graph_data = graph_response.json()
        labels = {node["label"] for node in graph_data["nodes"]}
        assert graph_data["document_id"] == document_a
        assert "Alice Monroe" in labels
        assert "Victor Chen" not in labels
        assert "Eleanor Harper" not in labels
        assert all(node["document_id"] == document_a for node in graph_data["nodes"])

        chat = client.post(
            "/api/v1/chat",
            headers=admin_headers,
            json={
                "question": "\u4e3b\u4eba\u516c\u662f\u8c01\uff1f",
                "selected_documents": [document_a],
                "collection": "private",
                "indexing_type": "lightrag",
            },
        )
        assert chat.status_code == 200
        chat_data = chat.json()
        assert chat_data["focus_document_id"] == document_a
        assert chat_data["focus_entity_id"]
        assert chat_data["focus_entity_label"] == "Alice Monroe"
        assert chat_data["graph"]["document_id"] == document_a
        assert chat_data["graph"]["focus_entity_id"] == chat_data["focus_entity_id"]
        focus_nodes = [node for node in chat_data["graph"]["nodes"] if node["is_focus"]]
        assert len(focus_nodes) == 1
        assert focus_nodes[0]["label"] == "Alice Monroe"

def test_document_management_requires_admin() -> None:
    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        unauthenticated_upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("private.txt", b"Private enterprise document.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
        )
        assert unauthenticated_upload.status_code == 401
        assert unauthenticated_upload.json()["detail"]["code"] == "AUTH_REQUIRED"

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("private.txt", b"Private enterprise document.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        document_id = upload.json()["id"]

        not_logged_in = client.post(f"/api/v1/documents/{document_id}/process?indexing_type=rag")
        assert not_logged_in.status_code == 401
        assert not_logged_in.json()["detail"]["code"] == "AUTH_REQUIRED"

        admin_process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert admin_process.status_code == 200
        assert admin_process.json()["document_id"] == document_id
        job_id = admin_process.json()["job_id"]

        anonymous_job_list = client.get(f"/api/v1/documents/{document_id}/jobs")
        assert anonymous_job_list.status_code == 401
        assert anonymous_job_list.json()["detail"]["code"] == "AUTH_REQUIRED"

        anonymous_job_status = client.get(f"/api/v1/documents/jobs/{job_id}")
        assert anonymous_job_status.status_code == 401
        assert anonymous_job_status.json()["detail"]["code"] == "AUTH_REQUIRED"

        admin_job_list = client.get(f"/api/v1/documents/{document_id}/jobs", headers=admin_headers)
        assert admin_job_list.status_code == 200

        admin_job_status = client.get(f"/api/v1/documents/jobs/{job_id}", headers=admin_headers)
        assert admin_job_status.status_code == 200
        assert admin_job_status.json()["id"] == job_id

        anonymous_delete = client.delete(f"/api/v1/documents/{document_id}")
        assert anonymous_delete.status_code == 401
        assert anonymous_delete.json()["detail"]["code"] == "AUTH_REQUIRED"

        second_upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("delete-me.txt", b"Admin deletable document.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "public"},
            headers=admin_headers,
        )
        assert second_upload.status_code == 200
        delete_document_id = second_upload.json()["id"]

        admin_delete = client.delete(f"/api/v1/documents/{delete_document_id}", headers=admin_headers)
        assert admin_delete.status_code == 200
        assert admin_delete.json()["document_id"] == delete_document_id


def test_chat_runtime_graph_relation_enhancement_returns_display_labels(monkeypatch) -> None:
    from app.schemas.graph import GraphEdge, GraphNode, GraphResponse
    from app.services.chat_service import ChatService

    with SessionLocal() as db:
        service = ChatService(db)
        monkeypatch.setattr(
            service.llm_service,
            "complete",
            lambda **kwargs: '{"relations":[{"edge_index":0,"display_label":"\\u7231\\u4eba/\\u4f34\\u4fa3","confidence":0.96}]}'
        )

        graph = GraphResponse(
            document_id="doc-runtime-graph",
            focus_entity_id="wang",
            focus_entity_label="Wang Jianchuan",
            nodes=[
                GraphNode(id="wang", label="Wang Jianchuan", type="person", is_focus=True),
                GraphNode(id="liu", label="Liu Yi", type="person"),
                GraphNode(id="adong", label="A Dong", type="person"),
            ],
            edges=[
                GraphEdge(
                    source="wang",
                    target="liu",
                    label="admiration",
                    description="Their relationship keeps deepening throughout the story.",
                    evidence="They become the most important person in each other's lives.",
                    score=12.0,
                ),
                GraphEdge(
                    source="wang",
                    target="adong",
                    label="colleague",
                    description="Wang Jianchuan is the shop owner and A Dong works as his employee.",
                    score=4.0,
                ),
            ],
        )

        enhanced = service._enhance_runtime_graph(
            graph=graph,
            question="Who stays around Wang Jianchuan, and what are their relationships?",
            answer="Liu Yi is central to Wang Jianchuan, and A Dong helps in the shop.",
            model_name="anthropic/claude-opus-4-7",
            focus_entity_label="Wang Jianchuan",
        )

    assert enhanced.edges[0].display_label == "\u7231\u4eba/\u4f34\u4fa3"
    assert enhanced.edges[0].display_source == "llm"
    assert enhanced.edges[0].label == "admiration"
    assert enhanced.edges[1].display_label == "\u540c\u4e8b/\u540c\u5b66"
    assert enhanced.edges[1].display_source == "heuristic"


def test_chat_runtime_graph_relation_heuristics_ignore_global_answer_text(monkeypatch) -> None:
    from app.schemas.graph import GraphEdge, GraphNode, GraphResponse
    from app.services.chat_service import ChatService

    with SessionLocal() as db:
        service = ChatService(db)
        monkeypatch.setattr(service.llm_service, "complete", lambda **kwargs: '{"relations":[]}')

        graph = GraphResponse(
            document_id="doc-runtime-graph-answer-noise",
            focus_entity_id="wang",
            focus_entity_label="Wang Jianchuan",
            nodes=[
                GraphNode(id="wang", label="Wang Jianchuan", type="person", is_focus=True),
                GraphNode(id="helper", label="A Dong", type="person"),
            ],
            edges=[
                GraphEdge(
                    source="wang",
                    target="helper",
                    label="colleague",
                    description="Wang Jianchuan and A Dong work together in the shop.",
                    evidence="A Dong helps Wang Jianchuan in the shop every day.",
                    score=3.0,
                )
            ],
        )

        enhanced = service._enhance_runtime_graph(
            graph=graph,
            question="\u738b\u5efa\u5ddd\u8eab\u8fb9\u90fd\u6709\u8c01\uff1f\u4ed6\u4eec\u662f\u4ec0\u4e48\u5173\u7cfb\uff1f",
            answer="\u5218\u6bc5\u548c\u8001\u5a18\u662f\u6bcd\u5b50\uff0c\u8fd9\u91cc\u7684\u56de\u7b54\u91cc\u53cd\u590d\u51fa\u73b0\u5bb6\u5ead\u5173\u7cfb\u5b57\u6837\u3002",
            model_name="anthropic/claude-opus-4-7",
            focus_entity_label="Wang Jianchuan",
        )

    assert enhanced.edges[0].display_label == "\u540c\u4e8b/\u540c\u5b66"
    assert enhanced.edges[0].display_label != "\u6bcd\u5973"
    assert enhanced.edges[0].display_source == "heuristic"


def test_chat_runtime_graph_prefers_relation_type_for_non_person_edges(monkeypatch) -> None:
    from app.schemas.graph import GraphEdge, GraphNode, GraphResponse
    from app.services.chat_service import ChatService

    with SessionLocal() as db:
        service = ChatService(db)
        monkeypatch.setattr(service.llm_service, "complete", lambda **kwargs: '{"relations":[]}')

        graph = GraphResponse(
            document_id="doc-runtime-graph-location",
            focus_entity_id="wang",
            focus_entity_label="Wang Jianchuan",
            nodes=[
                GraphNode(id="wang", label="Wang Jianchuan", type="person", is_focus=True),
                GraphNode(id="city", label="Jingdezhen", type="location"),
            ],
            edges=[
                GraphEdge(
                    source="wang",
                    target="city",
                    label="business",
                    description="Wang Jianchuan lives in Jingdezhen, runs a small business there, and also thinks about Liu Yi.",
                    evidence="The context mentions relationships, but this edge is still about Wang Jianchuan's city and business ties.",
                    score=2.0,
                )
            ],
        )

        enhanced = service._enhance_runtime_graph(
            graph=graph,
            question="\u738b\u5efa\u5ddd\u8eab\u8fb9\u90fd\u6709\u8c01\uff1f\u4ed6\u4eec\u662f\u4ec0\u4e48\u5173\u7cfb\uff1f",
            answer="\u56de\u7b54\u91cc\u53ef\u80fd\u63d0\u5230\u5218\u6bc5\u662f\u4f34\u4fa3\uff0c\u4f46\u4e0d\u5e94\u8be5\u628a\u57ce\u5e02\u8fb9\u8bbe\u6210\u4f34\u4fa3\u5173\u7cfb\u3002",
            model_name="anthropic/claude-opus-4-7",
            focus_entity_label="Wang Jianchuan",
        )

    assert enhanced.edges[0].display_label == "\u751f\u610f\u5f80\u6765"
    assert enhanced.edges[0].display_label != "\u7231\u4eba/\u4f34\u4fa3"
    assert enhanced.edges[0].display_source == "heuristic"


def test_identify_focus_entity_prefers_explicit_question_entity_over_chunk_candidates() -> None:
    import json

    from app.models.document import Document, DocumentChunk
    from app.models.kg import KgEntity
    from app.services.kg_service import KgService

    with SessionLocal() as db:
        document = Document(
            id="doc-focus-explicit-question",
            name="focus.txt",
            original_filename="focus.txt",
            file_type="TXT",
            collection="private",
            storage_path="storage/focus.txt",
            status="ready",
            current_indexing_type="lightrag",
            parser="docling",
        )
        chunk_store = DocumentChunk(
            id="chunk-focus-store",
            document_id=document.id,
            chunk_index=0,
            content="\u5e97\u91cc\u7684\u4e8b\u60c5\u88ab\u63d0\u5230\u5f88\u591a\u6b21\u3002",
            token_count=12,
            indexing_type="lightrag",
            metadata_json="{}",
            vector_id="vec-focus-store",
        )
        chunk_person = DocumentChunk(
            id="chunk-focus-person",
            document_id=document.id,
            chunk_index=1,
            content="\u738b\u5efa\u5ddd\u4e0e\u5218\u6bc5\u957f\u671f\u76f8\u4f34\u3002",
            token_count=12,
            indexing_type="lightrag",
            metadata_json="{}",
            vector_id="vec-focus-person",
        )
        entity_shop = KgEntity(
            id="ent-focus-shop",
            document_id=document.id,
            name="\u5e97",
            entity_type="location",
            aliases_json=json.dumps(["\u5c0f\u5e97"], ensure_ascii=False),
            mention_count=8,
            chunk_count=1,
            chapter_coverage=0.6,
            is_primary=False,
            source_chunk_id=chunk_store.id,
            score=12.0,
        )
        entity_wang = KgEntity(
            id="ent-focus-wang",
            document_id=document.id,
            name="\u738b\u5efa\u5ddd",
            entity_type="person",
            aliases_json=json.dumps(["\u8001\u738b"], ensure_ascii=False),
            mention_count=5,
            chunk_count=1,
            chapter_coverage=0.8,
            is_primary=True,
            source_chunk_id=chunk_person.id,
            score=9.5,
        )

        db.add_all([document, chunk_store, chunk_person, entity_shop, entity_wang])
        db.commit()

        service = KgService(db)
        focus_entity = service.identify_focus_entity(
            document_id=document.id,
            question="\u738b\u5efa\u5ddd\u8eab\u8fb9\u90fd\u6709\u8c01\uff1f\u4ed6\u4eec\u662f\u4ec0\u4e48\u5173\u7cfb\uff1f",
            answer="\u8fd9\u6bb5\u56de\u7b54\u91cc\u5148\u63d0\u5230\u5e97\uff0c\u518d\u63d0\u5230\u5176\u4ed6\u4e8b\u60c5\u3002",
            chunk_ids=[chunk_store.id],
        )

    assert focus_entity is not None
    assert focus_entity.name == "\u738b\u5efa\u5ddd"


def test_cancel_and_retry_document_job(monkeypatch) -> None:
    class DummyWorker:
        def enqueue(self, job_id: str) -> None:
            del job_id

    monkeypatch.setattr("app.api.routes.documents.get_processing_worker", lambda: DummyWorker())

    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("queue.txt", b"Queued processing content.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        document_id = upload.json()["id"]

        process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert process.status_code == 200
        job_id = process.json()["job_id"]
        assert process.json()["status"] == "queued"
        assert process.json()["progress_percent"] == 0

        cancel = client.post(f"/api/v1/documents/jobs/{job_id}/cancel", headers=admin_headers)
        assert cancel.status_code == 200
        cancel_payload = cancel.json()
        assert cancel_payload["status"] == "cancelled"
        assert cancel_payload["progress_message"] == "Processing cancelled."
        assert cancel_payload["cancel_requested"] is True

        retry = client.post(
            f"/api/v1/documents/{document_id}/jobs/{job_id}/retry",
            headers=admin_headers,
        )
        assert retry.status_code == 200
        assert retry.json()["status"] == "queued"
        assert retry.json()["progress_percent"] == 0
        assert retry.json()["job_id"] != job_id


def test_delete_is_scheduled_after_processing_cancel(monkeypatch) -> None:
    class DummyWorker:
        def enqueue(self, job_id: str) -> None:
            del job_id

    monkeypatch.setattr("app.api.routes.documents.get_processing_worker", lambda: DummyWorker())

    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("delete-after-cancel.txt", b"Delete after cancel should finish cleanly.", "text/plain")},
            data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        document_id = upload.json()["id"]

        process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=rag",
            headers=admin_headers,
        )
        assert process.status_code == 200
        job_id = process.json()["job_id"]

        with SessionLocal() as db:
            repository = DocumentRepository(db)
            job = repository.get_job_or_raise(job_id)
            document = repository.get_document_or_raise(document_id)
            job.status = "processing"
            job.progress_percent = 32
            job.progress_message = "LightRAG indexing started."
            repository.save_job(job)
            document.status = "processing"
            repository.save_document(document)

        delete_response = client.delete(f"/api/v1/documents/{document_id}", headers=admin_headers)
        assert delete_response.status_code == 200
        delete_payload = delete_response.json()
        assert delete_payload["status"] == "processing"
        assert "Delete scheduled" in delete_payload["detail"]

        listed_after_schedule = client.get("/api/v1/documents?collection=private")
        assert listed_after_schedule.status_code == 200
        assert all(item["id"] != document_id for item in listed_after_schedule.json()["items"])

        with SessionLocal() as db:
            repository = DocumentRepository(db)
            scheduled_job = repository.get_job_or_raise(job_id)
            assert scheduled_job.cancel_requested is True
            assert scheduled_job.delete_requested is True

        with SessionLocal() as db:
            ProcessingService(db).run_job(job_id)

        documents = client.get("/api/v1/documents?collection=private")
        assert documents.status_code == 200
        assert all(item["id"] != document_id for item in documents.json()["items"])


def test_chat_uses_server_side_deepseek_credentials(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200
        text = '{"choices":[{"message":{"content":"DeepSeek synthetic answer"}}]}'

        def json(self) -> dict[str, object]:
            return {
                "choices": [
                    {
                        "message": {
                            "content": "DeepSeek synthetic answer",
                        }
                    }
                ]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

        def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResponse:
            assert url == "https://api.deepseek.com/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-deepseek-key"
            assert json["model"] == "anthropic/claude-opus-4-7"
            assert isinstance(json["messages"], list)
            assert "Retrieved context:" in str(json["messages"][1]["content"])
            return FakeResponse()

    monkeypatch.setattr("app.services.llm_service.httpx.Client", FakeClient)
    monkeypatch.setenv("EKG_LLM_API_KEY", "test-deepseek-key")
    monkeypatch.setenv("EKG_LLM_ALLOW_FAKE_FALLBACK", "false")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            admin_headers = auth_headers(client, "admin", "admin123!")

            upload = client.post(
                "/api/v1/documents/upload",
                files={
                    "files": (
                        "deepseek.txt",
                        b"DeepSeek can answer with retrieved enterprise graph context.",
                        "text/plain",
                    )
                },
                data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
                headers=admin_headers,
            )
            assert upload.status_code == 200
            document_id = upload.json()["id"]

            process = client.post(
                f"/api/v1/documents/{document_id}/process?indexing_type=rag",
                headers=admin_headers,
            )
            assert process.status_code == 200
            wait_for_job(client, process.json()["job_id"], headers=admin_headers)

            chat = client.post(
                "/api/v1/chat",
                headers=admin_headers,
                json={
                    "question": "What does DeepSeek use to answer?",
                    "model": "anthropic/claude-opus-4-7",
                    "selected_documents": [document_id],
                    "collection": "private",
                },
            )
            assert chat.status_code == 200
            data = chat.json()
            assert data["answer"] == "DeepSeek synthetic answer"
            assert data["applied_settings"]["llm_model"] == "anthropic/claude-opus-4-7"
    finally:
        os.environ["EKG_LLM_API_KEY"] = ""
        os.environ["EKG_LLM_ALLOW_FAKE_FALLBACK"] = "true"
        get_settings.cache_clear()


def test_llm_service_retries_on_rate_limit(monkeypatch) -> None:
    attempts: list[dict[str, object]] = []
    delays: list[float] = []

    class FakeResponse:
        def __init__(self, status_code: int, text: str, payload: dict[str, object], headers: dict[str, str] | None = None) -> None:
            self.status_code = status_code
            self.text = text
            self._payload = payload
            self.headers = headers or {}

        def json(self) -> dict[str, object]:
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

        def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResponse:
            attempts.append({"url": url, "headers": headers, "json": json})
            if len(attempts) < 3:
                return FakeResponse(
                    429,
                    '{"message":"Request was rejected due to rate limiting. Details: TPM limit reached.","data":null}',
                    {"error": {"message": "rate limited"}},
                    {"Retry-After": "0.1"},
                )
            return FakeResponse(
                200,
                '{"choices":[{"message":{"content":"Retried answer"}}]}',
                {
                    "choices": [
                        {
                            "message": {
                                "content": "Retried answer",
                            }
                        }
                    ]
                },
            )

    monkeypatch.setattr("app.services.llm_service.httpx.Client", FakeClient)
    monkeypatch.setattr("app.services.llm_service.time.sleep", lambda seconds: delays.append(seconds))
    monkeypatch.setenv("EKG_LLM_API_BASE", "https://api.deepseek.com/v1")
    monkeypatch.setenv("EKG_LLM_API_KEY", "test-deepseek-key")
    monkeypatch.setenv("EKG_LLM_ALLOW_FAKE_FALLBACK", "false")
    monkeypatch.setenv("EKG_LLM_RATE_LIMIT_MAX_RETRIES", "4")
    monkeypatch.setenv("EKG_LLM_RATE_LIMIT_RETRY_DELAY_SECONDS", "3")
    monkeypatch.setenv("EKG_LLM_RATE_LIMIT_MAX_DELAY_SECONDS", "30")
    get_settings.cache_clear()

    try:
        from app.services.llm_service import LlmService

        answer = LlmService().complete(
            messages=[{"role": "user", "content": "hello"}],
            model_name="anthropic/claude-opus-4-7",
        )
        assert answer == "Retried answer"
        assert len(attempts) == 3
        assert delays == [0.1, 0.1]
    finally:
        os.environ["EKG_LLM_API_KEY"] = ""
        os.environ["EKG_LLM_ALLOW_FAKE_FALLBACK"] = "true"
        get_settings.cache_clear()


def test_chat_uses_siliconflow_alias_for_deepseek(monkeypatch) -> None:
    class FakeResponse:
        status_code = 200
        text = '{"choices":[{"message":{"content":"SiliconFlow synthetic answer"}}]}'

        def json(self) -> dict[str, object]:
            return {
                "choices": [
                    {
                        "message": {
                            "content": "SiliconFlow synthetic answer",
                        }
                    }
                ]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

        def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResponse:
            assert url == "https://api.siliconflow.cn/v1/chat/completions"
            assert headers["Authorization"] == "Bearer test-siliconflow-key"
            assert json["model"] == "anthropic/claude-opus-4-7"
            assert isinstance(json["messages"], list)
            assert "Retrieved context:" in str(json["messages"][1]["content"])
            return FakeResponse()

    monkeypatch.setattr("app.services.llm_service.httpx.Client", FakeClient)
    monkeypatch.setenv("EKG_LLM_API_BASE", "https://api.siliconflow.cn/v1")
    monkeypatch.setenv("EKG_LLM_API_KEY", "test-siliconflow-key")
    monkeypatch.setenv("EKG_LLM_ALLOW_FAKE_FALLBACK", "false")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            admin_headers = auth_headers(client, "admin", "admin123!")

            upload = client.post(
                "/api/v1/documents/upload",
                files={
                    "files": (
                        "siliconflow.txt",
                        b"SiliconFlow can serve DeepSeek chat models for grounded answers.",
                        "text/plain",
                    )
                },
                data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
                headers=admin_headers,
            )
            assert upload.status_code == 200
            document_id = upload.json()["id"]

            process = client.post(
                f"/api/v1/documents/{document_id}/process?indexing_type=rag",
                headers=admin_headers,
            )
            assert process.status_code == 200
            wait_for_job(client, process.json()["job_id"], headers=admin_headers)

            chat = client.post(
                "/api/v1/chat",
                headers=admin_headers,
                json={
                    "question": "What serves grounded answers here?",
                    "model": "anthropic/claude-opus-4-7",
                    "selected_documents": [document_id],
                    "collection": "private",
                },
            )
            assert chat.status_code == 200
            data = chat.json()
            assert data["answer"] == "SiliconFlow synthetic answer"
            assert data["applied_settings"]["llm_model"] == "anthropic/claude-opus-4-7"
    finally:
        os.environ["EKG_LLM_API_BASE"] = "https://api.deepseek.com/v1"
        os.environ["EKG_LLM_API_KEY"] = ""
        os.environ["EKG_LLM_ALLOW_FAKE_FALLBACK"] = "true"
        get_settings.cache_clear()


def test_embedding_service_batches_siliconflow_requests(monkeypatch) -> None:
    requests: list[dict[str, object]] = []

    class FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self.status_code = 200
            self._payload = payload
            self.text = "ok"

        def json(self) -> dict[str, object]:
            inputs = self._payload["input"]
            if isinstance(inputs, str):
                items = [inputs]
            else:
                items = list(inputs)
            return {
                "data": [
                    {
                        "embedding": [float(index), float(index) + 0.5],
                    }
                    for index, _ in enumerate(items)
                ]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

        def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResponse:
            assert url == "https://api.siliconflow.cn/v1/embeddings"
            assert headers["Authorization"] == "Bearer test-siliconflow-key"
            requests.append(json)
            return FakeResponse(json)

    monkeypatch.setattr("app.services.embedding_service.httpx.Client", FakeClient)
    monkeypatch.setenv("EKG_EMBEDDING_PROVIDER", "siliconflow")
    monkeypatch.setenv("EKG_SILICONFLOW_API_BASE", "https://api.siliconflow.cn/v1")
    monkeypatch.setenv("EKG_SILICONFLOW_API_KEY", "test-siliconflow-key")
    get_settings.cache_clear()

    try:
        from app.services.embedding_service import EmbeddingService

        texts = [f"text-{index}" for index in range(65)]
        vectors = EmbeddingService().embed_texts(texts, "BAAI/bge-m3")
        assert len(vectors) == 65
        assert [len(item["input"]) if isinstance(item["input"], list) else 1 for item in requests] == [64, 1]
    finally:
        os.environ["EKG_EMBEDDING_PROVIDER"] = "fake"
        os.environ["EKG_SILICONFLOW_API_BASE"] = "https://api.siliconflow.com/v1"
        os.environ["EKG_SILICONFLOW_API_KEY"] = ""
        get_settings.cache_clear()


def test_embedding_service_honors_batch_size_override(monkeypatch) -> None:
    requests: list[dict[str, object]] = []

    class FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self.status_code = 200
            self._payload = payload
            self.text = "ok"

        def json(self) -> dict[str, object]:
            inputs = self._payload["input"]
            if isinstance(inputs, str):
                items = [inputs]
            else:
                items = list(inputs)
            return {
                "data": [
                    {
                        "embedding": [float(index), float(index) + 0.5],
                    }
                    for index, _ in enumerate(items)
                ]
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb) -> bool:
            return False

        def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeResponse:
            assert url == "https://api.siliconflow.cn/v1/embeddings"
            assert headers["Authorization"] == "Bearer test-siliconflow-key"
            requests.append(json)
            return FakeResponse(json)

    monkeypatch.setattr("app.services.embedding_service.httpx.Client", FakeClient)
    monkeypatch.setenv("EKG_EMBEDDING_PROVIDER", "siliconflow")
    monkeypatch.setenv("EKG_SILICONFLOW_API_BASE", "https://api.siliconflow.cn/v1")
    monkeypatch.setenv("EKG_SILICONFLOW_API_KEY", "test-siliconflow-key")
    get_settings.cache_clear()

    try:
        from app.services.embedding_service import EmbeddingService

        texts = [f"text-{index}" for index in range(7)]
        vectors = EmbeddingService().embed_texts(texts, "BAAI/bge-m3", batch_size_override=3)
        assert len(vectors) == 7
        assert [len(item["input"]) if isinstance(item["input"], list) else 1 for item in requests] == [3, 3, 1]
    finally:
        os.environ["EKG_EMBEDDING_PROVIDER"] = "fake"
        os.environ["EKG_SILICONFLOW_API_BASE"] = "https://api.siliconflow.com/v1"
        os.environ["EKG_SILICONFLOW_API_KEY"] = ""
        get_settings.cache_clear()


def test_lightrag_chunk_progress_message_parser() -> None:
    from app.services.lightrag_service import (
        LightRagProgressUpdate,
        _parse_chunk_progress_message,
        _parse_lightrag_progress_message,
    )

    assert _parse_chunk_progress_message("Chunk 30 of 207 extracted 6 Ent + 6 Rel chunk-abc") == (30, 207)
    assert _parse_chunk_progress_message("not a chunk progress line") is None
    assert _parse_lightrag_progress_message("Chunk 30 of 207 extracted 6 Ent + 6 Rel chunk-abc") == (
        LightRagProgressUpdate(stage="chunk", current=30, total=207)
    )
    assert _parse_lightrag_progress_message("Merging stage 1/1: sample.txt") == (
        LightRagProgressUpdate(stage="merge", current=1, total=1)
    )
    assert _parse_lightrag_progress_message("Phase 1: Processing 731 entities from doc-1 (async: 4)") == (
        LightRagProgressUpdate(stage="entity_merge", count=731)
    )
    assert _parse_lightrag_progress_message("Phase 2: Processing 899 relations from doc-1 (async: 4)") == (
        LightRagProgressUpdate(stage="relation_merge", count=899)
    )
    assert _parse_lightrag_progress_message(
        "Phase 3: Updating final 731(700+31) entities and 899 relations from doc-1"
    ) == LightRagProgressUpdate(stage="graph_write")
    assert _parse_lightrag_progress_message("not a LightRAG progress line") is None


def test_lightrag_query_mode_mapping_supports_all_modes() -> None:
    from app.services.lightrag_service import LightRagService

    service = LightRagService()

    assert service.map_query_mode("local") == "local"
    assert service.map_query_mode("global") == "global"
    assert service.map_query_mode("hybrid") == "hybrid"
    assert service.map_query_mode("naive") == "naive"
    assert service.map_query_mode("mix") == "mix"
    assert service.map_query_mode("bypass") == "bypass"
    assert service.map_query_mode("vector") == "naive"
    assert service.map_query_mode("keyword") == "local"
    assert service.map_query_mode("lightrag") == "mix"


def test_lightrag_query_reports_reprocess_required_on_embedding_dim_mismatch(monkeypatch) -> None:
    from types import SimpleNamespace

    from app.core.errors import ServiceError
    from app.services.lightrag_service import LightRagService
    from app.schemas.settings import RuntimeSettingsSnapshot

    service = LightRagService()
    monkeypatch.setattr(service, "_ensure_real_llm_configured", lambda effective_settings=None: None)
    monkeypatch.setattr(
        service,
        "_create_rag",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("Embedding dim mismatch, expected: 1024, but loaded: 2560")),
    )
    monkeypatch.setattr(service, "workspace_path", lambda document_id: BACKEND_ROOT / "storage" / "lightrag" / document_id)

    document = SimpleNamespace(id="doc-dim-mismatch", name="mismatch.txt")
    workspace = service.workspace_path(document.id)
    workspace.mkdir(parents=True, exist_ok=True)

    try:
        try:
            service.query_documents(
                question="test",
                documents=[document],
                effective_settings=RuntimeSettingsSnapshot(
                    llm_model="anthropic/claude-opus-4-7",
                    embedding_model="BAAI/bge-m3",
                    rerank_model="Qwen/Qwen3-Reranker-8B",
                    parser="docling",
                ),
                query_mode="hybrid",
            )
        except ServiceError as exc:
            assert exc.status_code == 409
            assert exc.code == "DOCUMENT_REPROCESS_REQUIRED"
            assert "different embedding dimension" in exc.message
        else:
            raise AssertionError("Expected LightRAG query to require document reprocessing.")
    finally:
        if workspace.exists():
            workspace.rmdir()


def test_lightrag_processing_updates_chunk_progress_message(monkeypatch) -> None:
    from app.models.document import DocumentChunk
    from app.services.lightrag_service import LightRagIndexSnapshot, LightRagProgressUpdate

    class DummyWorker:
        def enqueue(self, job_id: str) -> None:
            del job_id

    monkeypatch.setattr("app.api.routes.documents.get_processing_worker", lambda: DummyWorker())
    monkeypatch.setattr(
        "app.services.processing_service.LightRagService.can_use_real_lightrag",
        lambda self, effective_settings=None: True,
    )

    observed: dict[str, object] = {}

    def fake_index_document(
        self,
        *,
        document,
        content,
        effective_settings,
        progress_callback=None,
    ):
        del self, effective_settings
        assert progress_callback is not None
        progress_callback(LightRagProgressUpdate(stage="chunk", current=30, total=207))
        progress_callback(LightRagProgressUpdate(stage="entity_merge", count=731))
        progress_callback(LightRagProgressUpdate(stage="relation_merge", count=899))
        progress_callback(LightRagProgressUpdate(stage="graph_write"))
        with SessionLocal() as db:
            repository = DocumentRepository(db)
            job = repository.get_latest_job_for_document(document.id)
            assert job is not None
            observed["progress_percent"] = job.progress_percent
            observed["progress_message"] = job.progress_message
        return LightRagIndexSnapshot(
            chunks=[
                DocumentChunk(
                    id="chunk-progress-1",
                    document_id=document.id,
                    chunk_index=0,
                    content=str(content),
                    token_count=12,
                    page_no=None,
                    indexing_type="lightrag",
                    metadata_json="{}",
                    vector_id="vec-progress-1",
                )
            ],
            entities=[],
            relations=[],
        )

    monkeypatch.setattr("app.services.processing_service.LightRagService.index_document", fake_index_document)

    with TestClient(app) as client:
        admin_headers = auth_headers(client, "admin", "admin123!")

        upload = client.post(
            "/api/v1/documents/upload",
            files={"files": ("chunk-progress.txt", b"Chunk progress should surface in job status.", "text/plain")},
            data={"indexing_type": "lightrag", "parser": "basic", "collection": "private"},
            headers=admin_headers,
        )
        assert upload.status_code == 200
        document_id = upload.json()["id"]

        process = client.post(
            f"/api/v1/documents/{document_id}/process?indexing_type=lightrag",
            headers=admin_headers,
        )
        assert process.status_code == 200
        job_id = process.json()["job_id"]

        with SessionLocal() as db:
            ProcessingService(db).run_job(job_id)

        assert observed["progress_percent"] == 92
        assert observed["progress_message"] == "\u56fe\u8c31\u5199\u5165\u4e2d"

        job = client.get(f"/api/v1/documents/jobs/{job_id}", headers=admin_headers)
        assert job.status_code == 200
        assert job.json()["status"] == "ready"
        assert job.json()["progress_percent"] == 100
        assert job.json()["progress_message"] == "Processing complete."


def test_lightrag_processing_maps_merge_stage_messages() -> None:
    from app.services.lightrag_service import LightRagProgressUpdate

    service = ProcessingService(SessionLocal())

    try:
        chunk_progress = service._build_lightrag_progress(
            update=LightRagProgressUpdate(stage="chunk", current=30, total=207)
        )
        entity_progress = service._build_lightrag_progress(
            update=LightRagProgressUpdate(stage="entity_merge", count=731)
        )
        relation_progress = service._build_lightrag_progress(
            update=LightRagProgressUpdate(stage="relation_merge", count=899)
        )
        graph_progress = service._build_lightrag_progress(update=LightRagProgressUpdate(stage="graph_write"))
    finally:
        service.db.close()

    assert chunk_progress.percent == 39
    assert chunk_progress.message == "\u5207\u6210\u4e86 207 \u4e2a chunk\u3002\u73b0\u5728\u5904\u7406\u5230 30/207"
    assert entity_progress.percent == 82
    assert entity_progress.message == "\u5b9e\u4f53\u5408\u5e76\u4e2d 731 \u9879"
    assert relation_progress.percent == 88
    assert relation_progress.message == "\u5173\u7cfb\u5408\u5e76\u4e2d 899 \u9879"
    assert graph_progress.percent == 92
    assert graph_progress.message == "\u56fe\u8c31\u5199\u5165\u4e2d"


def test_lightrag_async_loop_runner_reuses_single_event_loop() -> None:
    shared_lock: object | None = None

    async def acquire_shared_lock() -> int:
        nonlocal shared_lock
        if shared_lock is None:
            import asyncio

            shared_lock = asyncio.Lock()
        async with shared_lock:
            import asyncio

            return id(asyncio.get_running_loop())

    first_loop_id = _LIGHTRAG_ASYNC_LOOP_RUNNER.run(acquire_shared_lock())
    second_loop_id = _LIGHTRAG_ASYNC_LOOP_RUNNER.run(acquire_shared_lock())

    assert first_loop_id == second_loop_id


def test_chat_returns_structured_error_when_fallback_disabled_and_key_missing(monkeypatch) -> None:
    monkeypatch.setenv("EKG_LLM_API_KEY", "")
    monkeypatch.setenv("EKG_LLM_ALLOW_FAKE_FALLBACK", "false")
    get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            admin_headers = auth_headers(client, "admin", "admin123!")

            upload = client.post(
                "/api/v1/documents/upload",
                files={"files": ("missing-key.txt", b"Server-side key validation needs context.", "text/plain")},
                data={"indexing_type": "rag", "parser": "basic", "collection": "private"},
                headers=admin_headers,
            )
            assert upload.status_code == 200
            document_id = upload.json()["id"]

            process = client.post(
                f"/api/v1/documents/{document_id}/process?indexing_type=rag",
                headers=admin_headers,
            )
            assert process.status_code == 200
            wait_for_job(client, process.json()["job_id"], headers=admin_headers)

            response = client.post(
                "/api/v1/chat",
                headers=admin_headers,
                json={
                    "question": "Will this fail without a key?",
                    "selected_documents": [document_id],
                    "collection": "private",
                },
            )
            assert response.status_code == 503
            assert response.json()["detail"]["code"] == "LLM_SERVER_CONFIG_MISSING"
    finally:
        os.environ["EKG_LLM_API_KEY"] = ""
        os.environ["EKG_LLM_ALLOW_FAKE_FALLBACK"] = "true"
        get_settings.cache_clear()
