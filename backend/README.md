# Backend

FastAPI backend for the enterprise knowledge graph workspace.

## Run Locally

```powershell
cd backend
Copy-Item .env.example .env
docker compose -f docker-compose.postgres.yml up -d
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Useful endpoints:

- API base: `http://localhost:8000/api/v1`
- OpenAPI: `http://localhost:8000/docs`
- Fake model API: `http://localhost:8000/v1`

## Claude Server-Side Configuration

The browser should not send real LLM credentials anymore. Chat requests are proxied by the backend.

Set these variables in `backend/.env`:

```env
EKG_DEFAULT_LLM_MODEL=anthropic/claude-opus-4-7
EKG_LLM_API_BASE=https://api.anthropic.com/v1
EKG_LLM_API_KEY=your_anthropic_key
EKG_LLM_ALLOW_FAKE_FALLBACK=true
```

Model source priority during chat:

1. Request `model` override, if provided
2. Persisted value from `system_settings`
3. `EKG_DEFAULT_LLM_MODEL`

If `EKG_LLM_API_KEY` is empty:

- `EKG_LLM_ALLOW_FAKE_FALLBACK=true`: the backend falls back to the fake provider
- `EKG_LLM_ALLOW_FAKE_FALLBACK=false`: the chat API returns `503` with `detail.code = LLM_SERVER_CONFIG_MISSING`

## Authentication

Only the administrator signs in. Anonymous users can still use the public read-only APIs.

Seeded administrator credentials are created from environment variables on startup:

```env
EKG_AUTH_ADMIN_USERNAME=admin
EKG_AUTH_ADMIN_PASSWORD=admin123!
EKG_AUTH_TOKEN_TTL_HOURS=12
```

Legacy member environment variables are no longer consumed.

Auth endpoints:

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

Permission boundary:

- Anonymous: `GET /settings/models`, `GET /documents`, `POST /chat`, `GET /kg/search`, `GET /kg/graph`
- Admin only: document upload/process/job detail/retry/cancel/delete, `PUT /settings/models`

Protected endpoints return a consistent structure:

```json
{
  "detail": {
    "code": "AUTH_FORBIDDEN",
    "message": "Administrator privileges are required for this operation."
  }
}
```

## Single Global Knowledge Base

The product now behaves as one global knowledge base.

- New uploads are stored with `EKG_DEFAULT_COLLECTION=global`
- The legacy `documents.collection` database column still exists, but the app no longer exposes collection choices
- Old clients may still send `collection` in requests; the backend ignores it
- Public document responses no longer expose `collection`
- Chat, document listing, and graph retrieval all operate over the same global ready-document set

## Document Processing

Document processing is asynchronous.

Main endpoints:

- `POST /api/v1/documents/upload`
- `GET /api/v1/documents?status=ready&name=sample`
- `POST /api/v1/documents/{id}/process?indexing_type=rag`
- `GET /api/v1/documents/{id}/jobs` (admin)
- `GET /api/v1/documents/jobs/{job_id}` (admin)
- `POST /api/v1/documents/{id}/jobs/{job_id}/retry` (admin)
- `POST /api/v1/documents/jobs/{job_id}/cancel` (admin)
- `DELETE /api/v1/documents/{id}`

Job status flow:

- `queued`
- `processing`
- `ready`
- `failed`
- `cancelled`

Timeout is controlled by:

```env
EKG_PROCESSING_JOB_TIMEOUT_SECONDS=600
EKG_LIGHTRAG_LLM_MAX_ASYNC=8
EKG_LIGHTRAG_EMBEDDING_BATCH_NUM=64
EKG_EMBEDDING_BATCH_SIZE=64
```

The document list response includes:

- document `status`
- `latest_job`
- `failure_reason`

Worker crashes are logged and the failure reason is written back to job state when possible.

## Fake Model API

The repo keeps local deterministic model stubs for frontend integration and tests:

- `GET /v1/models`
- `POST /v1/embeddings`
- `POST /v1/rerank`
- `POST /v1/chat/completions`

## Database and Migrations

```powershell
alembic upgrade head
alembic downgrade -1
alembic revision --autogenerate -m "describe change"
```
