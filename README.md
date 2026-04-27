# 企业级知识图谱

一个基于 `FastAPI + Next.js` 的知识图谱与文档问答项目，当前产品形态已经收口为：

- 匿名用户前台：可查看文档列表、发起问答、查看图谱与图谱搜索、读取脱敏后的模型设置
- 管理员后台：需登录后才可上传文档、触发处理、重试/取消/删除任务、修改系统设置
- 单一全局知识库：不再区分 `public/private` 或多知识库，所有可用能力都围绕一个全局文档库展开

## 主要能力

- 文档上传与处理：支持 `RAG` 和 `LightRAG`
- 问答联动：从已就绪文档中检索上下文并返回答案
- 图谱浏览：支持图谱查看、实体搜索、聚焦节点切换
- 系统设置：支持模型、检索、图谱和处理参数配置
- 权限收口：只有管理员登录；普通用户默认为匿名访客

## 技术栈

### 后端

- FastAPI
- SQLAlchemy 2
- Alembic
- Pydantic 2
- SQLite / PostgreSQL
- LightRAG

### 前端

- Next.js 16
- React 19

## 目录结构

```text
.
|-- backend/
|   |-- alembic/
|   |-- app/
|   |-- tests/
|   |-- docker-compose.postgres.yml
|   |-- requirements.txt
|   `-- .env.example
|-- frontend/
|   |-- scripts/
|   |-- src/
|   |   |-- app/
|   |   |-- components/
|   |   `-- lib/
|   |-- package.json
|   `-- package-lock.json
`-- README.md
```

## 运行环境

- Python `3.11`
- Node.js `>= 20.9.0`
- Windows 下建议使用较新的 Node.js 版本

## 产品权限模型

### 匿名用户可用

- `GET /api/v1/documents`
- `POST /api/v1/chat`
- `GET /api/v1/kg/search`
- `GET /api/v1/kg/graph`
- `GET /api/v1/settings/models`

### 管理员专用

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`
- `POST /api/v1/documents/upload`
- `POST /api/v1/documents/{document_id}/process`
- `GET /api/v1/documents/{document_id}/jobs`
- `GET /api/v1/documents/jobs/{job_id}`
- `POST /api/v1/documents/{document_id}/jobs/{job_id}/retry`
- `POST /api/v1/documents/jobs/{job_id}/cancel`
- `DELETE /api/v1/documents/{document_id}`
- `PUT /api/v1/settings/models`

## 单一全局知识库说明

- 新上传的文档默认写入 `global`
- 数据库中的 `documents.collection` 列仍然保留，但只作为遗留字段
- 老客户端即使继续传 `collection`，后端也会忽略，不影响结果
- 前端与公开响应中不再暴露 `public/private` 产品概念

## 快速开始

### 1. 配置后端环境变量

```powershell
cd backend
Copy-Item .env.example .env
```

如果只想本地快速启动，可以直接用 SQLite：

```env
EKG_DATABASE_URL=sqlite:///./storage/app.db
```

本地最常用的环境变量：

- `EKG_DATABASE_URL`
- `EKG_CORS_ORIGINS`
- `EKG_LLM_API_BASE`
- `EKG_LLM_API_KEY`
- `EKG_LLM_ALLOW_FAKE_FALLBACK`
- `EKG_EMBEDDING_PROVIDER`
- `EKG_RERANK_PROVIDER`
- `EKG_AUTH_ADMIN_USERNAME`
- `EKG_AUTH_ADMIN_PASSWORD`

如果没有真实 LLM Key，又想先把聊天链路跑通，可以在开发环境里设置：

```env
EKG_LLM_ALLOW_FAKE_FALLBACK=true
```

### 2. 启动后端

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- API：`http://127.0.0.1:8000/api/v1`
- OpenAPI：`http://127.0.0.1:8000/docs`

### 3. 配置前端环境变量

```powershell
cd frontend
Copy-Item .env.local.example .env.local
```

前端使用 `NEXT_PUBLIC_API_BASE` 来指定后端 API 地址，默认值指向本地开发后端：

- `NEXT_PUBLIC_API_BASE`：后端 API 地址，默认 `http://localhost:8000/api/v1`

部署到其他环境时，修改 `.env.local` 中的 `NEXT_PUBLIC_API_BASE` 为实际地址即可。

### 4. 启动前端

```powershell
cd frontend
npm install
npm run dev
```

启动后可访问：

- 前端：`http://127.0.0.1:3000`

说明：

- 项目已经对 Windows 下非 ASCII 路径做了兼容处理，前端脚本会自动绕开 Next.js 的原生路径问题
- 建议优先使用 `http://127.0.0.1:3000`

## PostgreSQL 启动方式

如果你想切换到 PostgreSQL：

```powershell
cd backend
docker compose -f docker-compose.postgres.yml up -d
```

然后在 `backend/.env` 中把 `EKG_DATABASE_URL` 改成 PostgreSQL 连接串，再执行：

```powershell
alembic upgrade head
```

## 前端页面

- `/`：知识工作台
- `/documents`：文档库页面
- `/settings`：运行设置页面
- `/kg`：图谱页面

说明：

- 未登录时，右上角不会显示“文档库 / 运行设置”入口
- 但匿名用户仍可通过工作台中的轻量入口完成文档快速选择与问答

## 测试与构建

### 后端测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

### 前端构建

```powershell
cd frontend
npm run build
```

### 前端生产启动

```powershell
cd frontend
npm run start
```

## 常见问题

### 1. 前端能打开，但聊天失败

通常先检查：

- 后端是否已启动
- `EKG_LLM_API_BASE` / `EKG_LLM_API_KEY` 是否正确
- 如果没有真实 Key，是否开启了 `EKG_LLM_ALLOW_FAKE_FALLBACK=true`

### 2. 后端迁移失败

通常检查：

- Python 版本是否为 `3.11`
- `.env` 是否正确
- `EKG_DATABASE_URL` 是否可连通
- 是否已执行 `alembic upgrade head`

### 3. 上传或处理任务不可用

这是预期权限控制：

- 匿名用户可以看文档、选文档、问答、看图谱
- 只有管理员登录后才能上传、处理、重试、取消和删除文档

## 补充说明

- 后端更细的接口说明见 `backend/README.md`
- 前端源码主要在 `frontend/src/app`、`frontend/src/components`、`frontend/src/lib`
- 后端源码主要在 `backend/app`
