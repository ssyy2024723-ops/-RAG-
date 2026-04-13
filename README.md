# 企业级知识图谱

一个面向企业知识沉淀场景的文档问答与知识图谱工作台。项目采用 `FastAPI + Next.js` 架构，提供文档上传、解析处理、问答检索、图谱查询、参数配置和基础账号认证能力。

当前前端已经统一为 `Next.js 16 + React 19` 工作台应用，不再使用旧版静态 `html/js/css` 入口。

## 功能概览

- 文档库：上传文档、查看状态、触发 RAG / LightRAG 处理、重试、取消、删除
- 问答工作台：按会话组织消息，结合所选文档进行检索问答
- 图谱检查器：按文档加载图谱、搜索节点、查看节点详情和关联边
- 参数配置：模型、检索、解析、图谱范围等参数可本地保存并同步到后端
- 认证体系：支持管理员和普通成员两类账号

## 技术栈

### 后端

- FastAPI
- SQLAlchemy 2
- Alembic
- Pydantic 2 / pydantic-settings
- SQLite 或 PostgreSQL
- LightRAG

### 前端

- Next.js 16
- React 19
- React DOM 19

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
|   |-- next.config.mjs
|   |-- package.json
|   `-- package-lock.json
`-- README.md
```

## 环境要求

- Python `3.11`
- Node.js `>= 20.9.0`
- Windows 本地开发推荐 Node.js 22
- 数据库可选：
  - SQLite：适合本地快速启动
  - PostgreSQL：适合更接近生产的联调

说明：

- 前端脚本已处理 Windows 非 ASCII 路径问题，仓库放在中文目录下也可以运行 `npm run dev / build / start`
- 前端开发环境默认推荐使用 `http://localhost:3000`
- `http://127.0.0.1:3000` 也已兼容支持

## 快速开始

### 1. 配置后端环境变量

```powershell
cd backend
Copy-Item .env.example .env
```

首次本地启动，建议优先把数据库改成 SQLite：

```env
EKG_DATABASE_URL=sqlite:///./storage/app.db
```

至少检查这些配置项：

- `EKG_DATABASE_URL`
- `EKG_CORS_ORIGINS`
- `EKG_LLM_API_BASE`
- `EKG_LLM_API_KEY`
- `EKG_EMBEDDING_PROVIDER`
- `EKG_RERANK_PROVIDER`
- `EKG_AUTH_ADMIN_USERNAME`
- `EKG_AUTH_ADMIN_PASSWORD`
- `EKG_AUTH_MEMBER_USERNAME`
- `EKG_AUTH_MEMBER_PASSWORD`

### 2. 安装并启动后端

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

后端访问地址：

- API 根路径：`http://127.0.0.1:8000/api/v1`
- OpenAPI 文档：`http://127.0.0.1:8000/docs`
- 根路径：`http://127.0.0.1:8000/`

### 3. 安装并启动前端

```powershell
cd frontend
npm install
npm run dev
```

前端访问地址：

- 推荐：`http://localhost:3000`
- 兼容：`http://127.0.0.1:3000`

说明：

- 本地文档和浏览器书签请优先使用 `http://localhost:3000`
- 当前 `next.config.mjs` 已显式允许 `127.0.0.1` 作为开发访问域名，避免页面能打开但按钮无响应

## PostgreSQL 启动方式

如果你希望用 PostgreSQL 联调：

```powershell
cd backend
docker compose -f docker-compose.postgres.yml up -d
```

默认值：

- 数据库名：`enterprise_kg`
- 用户名：`postgres`
- 密码：`postgres`
- 端口：`5432`

然后把 `.env` 中的 `EKG_DATABASE_URL` 改为 PostgreSQL 连接串，再执行迁移并启动后端。

## 默认账号

系统启动时会自动确保两个种子账号存在，账号名和密码取自 `.env`：

- 管理员：`EKG_AUTH_ADMIN_USERNAME` / `EKG_AUTH_ADMIN_PASSWORD`
- 成员：`EKG_AUTH_MEMBER_USERNAME` / `EKG_AUTH_MEMBER_PASSWORD`

默认示例值见 `backend/.env.example`，正式使用前请改成自己的密码。

## 前端路由

- `/`：统一工作台
- `/documents`：进入工作台并默认打开文档库抽屉
- `/settings`：进入工作台并默认打开设置抽屉
- `/kg`：进入工作台并默认展开图谱区域

## 后端接口概览

### 认证

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

### 聊天

- `POST /api/v1/chat`

### 文档

- `GET /api/v1/documents`
- `POST /api/v1/documents/upload`
- `POST /api/v1/documents/{document_id}/process`
- `GET /api/v1/documents/{document_id}/jobs`
- `GET /api/v1/documents/jobs/{job_id}`
- `POST /api/v1/documents/{document_id}/jobs/{job_id}/retry`
- `POST /api/v1/documents/jobs/{job_id}/cancel`
- `DELETE /api/v1/documents/{document_id}`

### 图谱

- `GET /api/v1/kg/search`
- `GET /api/v1/kg/graph`

### 设置

- `GET /api/v1/settings/models`
- `PUT /api/v1/settings/models`

## 常用命令

### 前端

```powershell
cd frontend
npm run dev
npm run build
npm run start
```

### 后端测试

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/test_api.py -q
```

## 常见问题

### 1. 页面能打开，但按钮没反应

优先检查你访问的是不是 `http://localhost:3000`。  
开发环境虽然也支持 `http://127.0.0.1:3000`，但如果本地环境残留旧缓存，先切回 `localhost` 最稳妥。

### 2. 后端启动失败

优先检查：

- Python 是否是 `3.11`
- `.env` 是否存在
- `EKG_DATABASE_URL` 是否有效
- 是否执行过 `alembic upgrade head`

### 3. 模型能力不可用

项目支持假模型回退与真实模型接入两种模式：

- 仅做前后端联调时，可先使用 `fake` provider
- 需要真实嵌入、重排、问答效果时，请在 `.env` 中补齐对应模型服务地址和 API Key

## 说明

- 前端源码主要位于 `frontend/src/app`、`frontend/src/components`、`frontend/src/lib`
- 后端源码主要位于 `backend/app`
- 当前前后端接口契约维持不变，前端仍通过 `/auth`、`/documents`、`/chat`、`/kg`、`/settings/models` 与后端交互
