# 企业级知识图谱

一个面向企业知识检索场景的前后端分离项目，提供文档上传、异步索引、RAG 问答、LightRAG 问答、知识图谱浏览、系统配置管理和基础鉴权能力。

当前仓库已经不是早期的静态演示页，而是一套可运行的完整系统：

- 前端：原生 HTML + CSS + JavaScript 的单页控制台
- 后端：FastAPI + SQLAlchemy + Alembic
- 检索：向量检索 + 关键词匹配 + 可选 rerank
- 图谱：文档级知识图谱抽取、检索与可视化
- 索引：支持经典 RAG 和 LightRAG 两种路径

## 功能概览

- 文档管理
  支持上传文档、查看文档列表、查看处理状态、重试任务、取消任务、删除文档。
- 异步处理
  文档索引通过后台任务执行，支持排队、处理中、完成、失败、取消等状态。
- RAG 问答
  对已就绪文档做 embedding 检索、候选文档筛选、可选 rerank，并基于检索结果生成回答。
- LightRAG 问答
  支持真实 LightRAG 工作流；当真实 LLM 凭证不可用时，后端会退回兼容模式。
- 知识图谱
  支持实体搜索、局部图谱拉取、聊天结果联动聚焦、图谱 JSON 导出。
- 系统配置
  可配置 LLM、Embedding、Rerank、检索模式、chunk 参数、LightRAG 高级参数、图谱展示参数。
- 鉴权与角色
  内置 `admin` 和 `member` 两类账号，管理员可执行上传、处理、删除、配置变更等敏感操作。

## 项目结构

```text
.
├─ backend/
│  ├─ app/
│  │  ├─ api/
│  │  ├─ core/
│  │  ├─ models/
│  │  ├─ repositories/
│  │  ├─ schemas/
│  │  ├─ services/
│  │  └─ workers/
│  ├─ alembic/
│  ├─ requirements.txt
│  ├─ alembic.ini
│  └─ docker-compose.postgres.yml
├─ frontend/
│  ├─ index.html
│  ├─ app.js
│  ├─ styles.css
│  └─ dev-static-server.js
└─ README.md
```

## 技术架构

### 前端

- 原生单页应用，核心文件为 `frontend/index.html`、`frontend/app.js`、`frontend/styles.css`
- 负责登录、会话管理、文档上传、任务轮询、聊天问答、图谱展示、配置编辑
- 使用 `localStorage` 保存本地会话、UI 配置和登录态

### 后端

- FastAPI 提供 REST API
- SQLAlchemy 管理数据库模型
- Alembic 管理数据库迁移
- 启动时会检查数据库连通性和 schema 是否已初始化
- 后台处理线程会在应用生命周期内自动启动，并恢复待处理任务

### 检索与图谱

- 经典 RAG
  基于 chunk 切分、embedding 检索、候选文档筛选、可选 rerank、LLM 生成回答。
- LightRAG
  当服务端配置了可用 LLM 凭证时，走真实 LightRAG 工作流；否则回退到兼容模式。
- 知识图谱
  既支持从文档 chunk 中抽取实体与关系，也支持基于 LightRAG 索引导出图谱结果。

## 当前支持的文档类型

内置解析逻辑按文件扩展名工作，当前实际支持：

- `.pdf`
- `.docx`
- `.json`
- 其他 UTF-8 文本类文件，例如 `.txt`、`.md`

说明：

- 前端设置中虽然展示了 `docling`、`azure-di`、`adobe-pdf`、`basic` 等解析器选项，但当前后端内置解析器仍以文件扩展名解析为主。
- `parser` 配置会被保存并随任务记录，但现阶段并不会切换到外部解析服务。

## 运行要求

- Python 3.11 或更高版本
- 建议使用 PostgreSQL 16
- 也支持 SQLite 作为轻量本地调试方案
- 前端只需要一个静态文件服务器

## 快速开始

### 1. 启动 PostgreSQL

推荐直接使用仓库内的 Docker Compose：

```powershell
cd backend
docker compose -f docker-compose.postgres.yml up -d
```

默认数据库配置：

- 数据库名：`enterprise_kg`
- 用户名：`postgres`
- 密码：`postgres`
- 端口：`5432`

### 2. 安装后端依赖

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. 配置环境变量

```powershell
cd backend
Copy-Item .env.example .env
```

最少需要关注这些配置：

- `EKG_DATABASE_URL`
  数据库连接串，默认示例使用 PostgreSQL。
- `EKG_LLM_API_BASE`
  LLM 的 OpenAI 兼容接口地址。
- `EKG_LLM_API_KEY`
  服务端 LLM 密钥。
- `EKG_LLM_ALLOW_FAKE_FALLBACK`
  是否在未配置真实 LLM 时启用 fake fallback。
- `EKG_EMBEDDING_PROVIDER`
  Embedding provider，默认可配 `siliconflow` 或使用 fake。
- `EKG_RERANK_PROVIDER`
  Rerank provider，默认可配 `siliconflow` 或使用 fake。
- `EKG_SILICONFLOW_API_KEY`
  使用 SiliconFlow 时需要配置。

### 4. 初始化数据库

后端启动前必须先执行迁移：

```powershell
cd backend
alembic upgrade head
```

如果没有执行这一步，应用启动时会直接报错：

```text
Database schema is not initialized. Run `alembic upgrade head` first.
```

### 5. 启动后端

```powershell
cd backend
.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后可访问：

- API 根路径：`http://127.0.0.1:8000/api/v1`
- OpenAPI 文档：`http://127.0.0.1:8000/docs`

### 6. 启动前端

推荐直接使用 Python 静态服务器：

```powershell
cd frontend
python -m http.server 3000
```

然后访问：

```text
http://127.0.0.1:3000
```

前端默认请求后端地址：

```text
http://localhost:8000/api/v1
```

如需修改，可在前端设置页中调整 Backend API 地址。

## 默认账号

应用启动时会自动创建两个种子账号：

- 管理员：`admin` / `admin123!`
- 普通成员：`member` / `member123!`

可通过环境变量覆盖：

- `EKG_AUTH_ADMIN_USERNAME`
- `EKG_AUTH_ADMIN_PASSWORD`
- `EKG_AUTH_MEMBER_USERNAME`
- `EKG_AUTH_MEMBER_PASSWORD`

## 权限说明

### 无需登录

- `POST /api/v1/chat`
  可以直接调用，但未登录时后端只提供纯 LLM 回答，不会使用知识库文档。
- `GET /api/v1/documents`
- `GET /api/v1/documents/{document_id}/jobs`
- `GET /api/v1/documents/jobs/{job_id}`
- `GET /api/v1/kg/search`
- `GET /api/v1/kg/graph`
- `GET /api/v1/settings/models`
  未登录或非管理员时会返回脱敏后的配置。

### 需要登录

- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

### 仅管理员可用

- `POST /api/v1/documents/upload`
- `POST /api/v1/documents/{document_id}/process`
- `POST /api/v1/documents/{document_id}/jobs/{job_id}/retry`
- `POST /api/v1/documents/jobs/{job_id}/cancel`
- `DELETE /api/v1/documents/{document_id}`
- `PUT /api/v1/settings/models`

## 核心接口

### 认证

- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

### 聊天

- `POST /api/v1/chat`

关键请求字段：

- `question`
- `selected_documents`
- `retrieval_mode`
- `lightrag_query_mode`
- `top_k_chunks`
- `rerank_top_n`
- `use_rerank`
- `include_sources`
- `graph_node_limit`
- `graph_focus_depth`

返回结果包含：

- `answer`
- `sources`
- `graph`
- `applied_settings`
- `focus_entity_id`
- `focus_entity_label`
- `focus_document_id`

### 文档

- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `POST /api/v1/documents/{document_id}/process`
- `GET /api/v1/documents/{document_id}/jobs`
- `GET /api/v1/documents/jobs/{job_id}`
- `POST /api/v1/documents/{document_id}/jobs/{job_id}/retry`
- `POST /api/v1/documents/jobs/{job_id}/cancel`
- `DELETE /api/v1/documents/{document_id}`

### 图谱

- `GET /api/v1/kg/search`
- `GET /api/v1/kg/graph`

### 系统设置

- `GET /api/v1/settings/models`
- `PUT /api/v1/settings/models`

## 典型使用流程

### 文档入库

1. 管理员登录前端。
2. 上传文档后创建索引任务并等待文档进入 `ready` 状态。
3. 选择处理方式：`rag` 或 `lightrag`。
4. 等待异步任务完成，文档状态变为 `ready`。

### 问答检索

1. 在工作台选择集合和文档。
2. 输入问题并发送。
3. 后端根据当前配置执行 RAG 或 LightRAG 检索。
4. 前端展示答案、引用片段和联动图谱。

### 图谱探索

1. 通过聊天结果自动聚焦到主文档和主实体。
2. 使用图谱搜索定位实体。
3. 拉取局部图谱，查看节点详情、证据和关系。
4. 如有需要可导出图谱 JSON。

## 配置说明

系统设置分成几类：

- 资源配置
  Backend API、LLM、Embedding、Rerank、解析器。
- 检索配置
  `retrieval_document_count`、`top_k_chunks`、`rerank_top_n`、`retrieval_mode`、`lightrag_query_mode`。
- 索引配置
  `chunk_size`、`chunk_overlap`、`chunk_unit`、`embedding_dimension`、`processing_timeout_seconds`。
- 图谱配置
  `graph_node_limit`、`graph_focus_depth`。
- 高级配置
  `lightrag_llm_max_async`、`lightrag_embedding_batch_num`、`embedding_batch_size`。

注意：

- `rerank_top_n` 不能小于 `top_k_chunks`
- `chunk_overlap` 必须小于 `chunk_size`
- `embedding_dimension` 可以为 `auto` 或正整数
- 未登录或非管理员获取配置时，密钥字段会被脱敏

## LightRAG 说明

项目当前实现了两种 LightRAG 运行模式：

- 真实 LightRAG
  需要可用的服务端 LLM 地址和密钥，且 `lightrag-hku` 依赖可正常工作。
- 兼容回退模式
  当真实 LightRAG 不可用时，后端仍会以 `lightrag` 类型建立 chunk、embedding 和图谱数据，保证主流程可继续使用。

如果你希望启用真实 LightRAG，至少需要：

- `EKG_LLM_API_BASE`
- `EKG_LLM_API_KEY`
- 可用的 embedding 配置

否则聊天或索引会退回兼容模式，或者在强制要求真实能力时返回 `503`。

## 数据库存储与文件存储

默认存储根目录由 `EKG_STORAGE_ROOT` 控制，主要会生成这些内容：

- `storage/app.db`
  使用 SQLite 时的数据库文件。
- `storage/uploads/raw`
  原始上传文件。
- `storage/uploads/parsed`
  预留的解析输出目录。
- `storage/uploads/temp`
  临时目录。
- `storage/lightrag/{document_id}`
  LightRAG 工作目录。

## 已安装的主要 Python 依赖

- `fastapi`
- `uvicorn[standard]`
- `sqlalchemy`
- `alembic`
- `psycopg[binary]`
- `pydantic`
- `pydantic-settings`
- `python-multipart`
- `httpx`
- `pypdf`
- `python-docx`
- `lightrag-hku`

## 常见问题

### 1. 后端启动时报 schema 未初始化

先执行：

```powershell
cd backend
alembic upgrade head
```

### 2. 聊天返回 503

通常是服务端未配置真实 LLM，并且：

- `EKG_LLM_ALLOW_FAKE_FALLBACK=false`

这时需要补齐：

- `EKG_LLM_API_BASE`
- `EKG_LLM_API_KEY`

### 3. 选择了文档但聊天提示需要重建索引

通常是 embedding 维度或 provider 发生了变化，导致历史 chunk 与当前查询向量不兼容。重新处理该文档即可。

### 4. LightRAG 无法工作

优先检查：

- 是否配置了真实服务端 LLM 凭证
- `lightrag-hku` 是否已正确安装
- 当前 embedding 模型维度是否与既有索引一致

## 开发备注

- 后端启动时会自动创建默认账号和默认系统设置
- 处理任务会在应用启动后自动恢复未完成作业
- 文档删除采用软删除，并会清理相关文件和 LightRAG 工作目录
- 前端是静态资源工程，不依赖 React、Vue 或 Next.js

## License

仓库当前未声明统一项目许可证。
