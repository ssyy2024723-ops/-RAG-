# Enterprise Knowledge Graph

Enterprise Knowledge Graph is a FastAPI + Next.js application for document processing, chat, and knowledge graph workflows.

The frontend is now a single Next.js 16 + React 19 app. Old static `html/js/css` entrypoints are no longer used.

Frontend commands:

- `npm run dev`
- `npm run build`
- `npm run start`

## Stack

### Backend

- FastAPI
- SQLAlchemy 2
- Alembic
- Pydantic 2 / pydantic-settings
- PostgreSQL 16 or SQLite
- LightRAG
- PyPDF
- python-docx

### Frontend

- Next.js 16
- React 19
- React DOM 19

## Repository Layout

```text
.
|-- backend/
|   |-- app/
|   |-- alembic/
|   |-- tests/
|   |-- docker-compose.postgres.yml
|   |-- requirements.txt
|   `-- .env.example
|-- frontend/
|   |-- src/
|   |   |-- app/
|   |   |-- components/
|   |   `-- lib/
|   |-- scripts/
|   |-- jsconfig.json
|   |-- next.config.mjs
|   |-- package.json
|   `-- package-lock.json
`-- README.md
```

## Requirements

### Backend

- Python 3.11
- PostgreSQL 16, or SQLite for local development

### Frontend

- Node.js `>= 20.9.0`
- Node.js 22 is recommended for local development

On Windows, the frontend scripts automatically handle non-ASCII workspace paths, so `npm run dev`, `npm run build`, and `npm run start` work from the current repository location.

## Backend Setup

### 1. Start PostgreSQL (optional)

If you want PostgreSQL, use the provided Compose file:

```powershell
cd backend
docker compose -f docker-compose.postgres.yml up -d
```

Default values:

- database: `enterprise_kg`
- username: `postgres`
- password: `postgres`
- port: `5432`

If you want SQLite instead, set this in `.env`:

```env
EKG_DATABASE_URL=sqlite:///./storage/app.db
```

### 2. Configure environment variables

```powershell
cd backend
Copy-Item .env.example .env
```

Review at least these values:

- `EKG_DATABASE_URL`
- `EKG_STORAGE_ROOT`
- `EKG_CORS_ORIGINS`
- `EKG_LLM_API_BASE`
- `EKG_LLM_API_KEY`
- `EKG_EMBEDDING_PROVIDER`
- `EKG_RERANK_PROVIDER`
- `EKG_SILICONFLOW_API_KEY`
- `EKG_AUTH_ADMIN_USERNAME`
- `EKG_AUTH_ADMIN_PASSWORD`
- `EKG_AUTH_MEMBER_USERNAME`
- `EKG_AUTH_MEMBER_PASSWORD`

The frontend dev server uses:

- `http://127.0.0.1:3000`
- `http://localhost:3000`

### 3. Install backend dependencies

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Run database migrations

```powershell
cd backend
.venv\Scripts\Activate.ps1
alembic upgrade head
```

### 5. Start the backend

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Available endpoints:

- API root: `http://127.0.0.1:8000/api/v1`
- OpenAPI docs: `http://127.0.0.1:8000/docs`
- compatibility prefix: `http://127.0.0.1:8000/v1`

## Frontend Setup

The frontend no longer uses `python -m http.server`, `dev-static-server.js`, or standalone html files.

### Development

```powershell
cd frontend
npm install
npm run dev
```

### Build

```powershell
cd frontend
npm run build
```

### Production

```powershell
cd frontend
npm run start
```

Frontend URLs:

- `http://127.0.0.1:3000`
- `http://localhost:3000`

## Frontend Routes

- `/`
- `/documents`
- `/kg`
- `/settings`

## Backend API Surface

### Auth

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

### Chat

- `POST /api/v1/chat`

### Documents

- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `POST /api/v1/documents/{document_id}/process`
- `GET /api/v1/documents/{document_id}/jobs`
- `GET /api/v1/documents/jobs/{job_id}`
- `POST /api/v1/documents/{document_id}/jobs/{job_id}/retry`
- `POST /api/v1/documents/jobs/{job_id}/cancel`
- `DELETE /api/v1/documents/{document_id}`

### Knowledge Graph

- `GET /api/v1/kg/search`
- `GET /api/v1/kg/graph`

### Settings

- `GET /api/v1/settings/models`
- `PUT /api/v1/settings/models`

## Notes

- Frontend source code lives in `frontend/src/app`, `frontend/src/components`, and `frontend/src/lib`
- Frontend local state restoration still uses `localStorage`
- Backend API contracts stay unchanged; the frontend still uses `/auth`, `/documents`, `/chat`, `/kg`, and `/settings/models`

## Backend Tests

```powershell
cd backend
python -m pytest tests/test_api.py -q
```
