# 企业级知识图谱

一个基于 `FastAPI + Next.js` 的知识图谱与文档问答项目，采用 **Milvus 向量数据库** 存储 Embedding 并实现 ANN 语义检索，集成 **LangGraph Agent** 实现自主工具调用与多轮对话，支持文档上传、双模 RAG 问答、知识图谱可视化。

![首页](tests/screenshots/01-homepage.png)

## ✨ 主要特性

- 📄 **文档管理**：支持多种格式文档上传与处理（RAG / LightRAG），居中弹窗 + 标签导航（上传 / 文档库 / 分类管理）
- 🤖 **LangGraph Agent 智能问答**：LLM 自主决策调用工具（知识库搜索 / LightRAG 检索 / 知识图谱查询 / 文档列表），支持多轮对话记忆
- 💬 **经典 RAG 降级**：LLM API 不可用时自动回退至 ChatService 确定性检索管线
- 🕸️ **知识图谱**：LightRAG + MilvusVectorDBStorage 构建，可视化浏览、实体搜索、节点聚焦
- 💾 **聊天会话**：多会话管理，自动保存聊天历史，支持导出
- ⚙️ **灵活配置**：模型配置分为聊天 Agent / 向量模型 / 重排序模型 / 系统 四个独立卡片，点击弹出 mini-modal 编辑
- 🎨 **侧边栏导航**：260px IDE 风格垂直导航栏，工作台 / 文档管理 / 系统设置一键切换
- 🔐 **权限管理**：匿名访问 + 管理员后台双模式
- 🐳 **Docker 编排**：一键部署前端 + 后端 + PostgreSQL + Milvus 全栈服务
- 🧪 **Playwright E2E 测试**：16 个浏览器自动化测试覆盖登录、上传、配置、Agent 对话全流程
- 🔄 **CI/CD 集成**：自动测试、代码检查、Docker 镜像构建与自动部署
- 🎯 **优雅降级**：Milvus 不可用时自动切换词法检索，Agent 异常时自动回退经典管线

## 📸 界面预览

### 文档管理
![文档页面](tests/screenshots/02-documents.png)

### 知识图谱
![知识图谱](tests/screenshots/03-knowledge-graph.png)

### 系统设置
![设置页面](tests/screenshots/04-settings.png)

### 登录流程
<table>
<tr>
<td><img src="tests/screenshots/05-login-menu.png" alt="登录菜单" width="400"/></td>
<td><img src="tests/screenshots/06-login-modal.png" alt="登录模态框" width="400"/></td>
</tr>
</table>

## 🏗️ 技术栈

### 后端
- **FastAPI** - 现代化 Python Web 框架
- **LangGraph** - AI Agent 状态图引擎（LLM 自主决策 + 工具调用）
- **LangChain-OpenAI** - 统一 LLM 接口（DeepSeek / OpenAI 兼容）
- **SQLAlchemy 2** - ORM 数据库操作
- **Alembic** - 数据库迁移
- **Pydantic 2** - 数据验证
- **SQLite / PostgreSQL** - 数据存储
- **Milvus** - 向量数据库 (HNSW + COSINE ANN 检索)
- **LightRAG** - 知识图谱构建

### 前端
- **Next.js 16** - React 框架
- **React 19** - UI 库
- **Playwright** - 浏览器端到端自动化测试

## 🤖 Agent 架构

问答请求经过 **LangGraph Agent** 处理，LLM 自主决策调用哪个工具：

```
POST /api/v1/chat
  │
  ▼
AgentService.ask()
  ├─ 检查 LLM API Key 是否配置 → 未配置则降级到 ChatService
  ├─ 加载已处理文档列表（自动分离 RAG / LightRAG）
  ├─ 组装 4 个工具，对接真实后端服务
  │   ├─ search_knowledge_base  → Embedding → Milvus ANN → 词法兜底 → Rerank
  │   ├─ search_lightrag        → LightRAGService.query_documents()
  │   ├─ lookup_knowledge_graph → KgService 实体搜索 + BFS 子图
  │   └─ list_available_documents → Document 仓库
  │
  └─ LangGraph 状态图（call_model ⇄ tool_executor → END）
      ├─ SQLite Checkpointer（thread_id = session_id，多轮记忆）
      ├─ LLM 调用 3 次重试 + 指数退避
      └─ recursion_limit = 10（防止无限循环）
```

**Agent 异常时**自动降级到 `ChatService` 确定性检索管线，确保服务不中断。

## 📁 目录结构

```text
.
├── .github/             # GitHub CI/CD 工作流
│   └── workflows/
│       ├── ci.yml      # 自动测试与代码检查
│       └── deploy.yml  # 手动触发自动部署
├── backend/             # 后端服务 (FastAPI)
│   ├── alembic/        # 数据库迁移
│   ├── app/
│   │   ├── agent/      # LangGraph Agent 模块
│   │   │   ├── graph.py        # 状态图引擎（call_model ⇄ tool_executor）
│   │   │   ├── tools.py        # Tool Factory（4 个工具）
│   │   │   ├── tool_impls.py   # 真实工具实现（对接后端服务）
│   │   │   ├── state.py        # AgentState 状态定义
│   │   │   └── config.py       # Checkpoint 路径配置
│   │   ├── api/        # API 路由 (chat, sessions, documents, kg, settings, auth)
│   │   ├── core/       # 配置、数据库、错误处理
│   │   ├── models/     # 数据模型 (含 ChatSession / ChatMessage)
│   │   ├── schemas/    # Pydantic 校验
│   │   └── services/   # 业务服务（AgentService / ChatService 降级 / KG / LightRAG 等）
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/            # 前端应用 (Next.js 16 + React 19)
│   ├── src/
│   │   ├── app/        # Next.js 页面
│   │   ├── components/ # React 组件
│   │   ├── styles/     # CSS Modules (ui-kit, dashboard)
│   │   └── lib/        # 工具库与 hook
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml   # 完整编排: 前端 + 后端 + PostgreSQL + Milvus
├── tests/               # E2E 与 API 测试
│   ├── api/
│   ├── e2e/
│   ├── security/
│   └── screenshots/
└── README.md
```

## 🚀 快速开始

### 环境要求

- Python `3.11`
- Node.js `>= 20.9.0`
- Docker - 用于 PostgreSQL + Milvus (生产部署)

### 1. 后端设置

```powershell
# 进入后端目录
cd backend

# 复制环境变量配置
Copy-Item .env.example .env

# 创建虚拟环境
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
alembic upgrade head

# 启动服务
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**后端服务地址**：
- API: `http://127.0.0.1:8000/api/v1`
- 文档: `http://127.0.0.1:8000/docs`

### 2. 前端设置

```powershell
# 进入前端目录
cd frontend

# 复制环境变量配置
Copy-Item .env.local.example .env.local

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

**前端访问地址**: `http://127.0.0.1:3000`

### 3. 环境变量配置

#### 后端 `.env`

```env
# 数据库（SQLite 快速开始）
EKG_DATABASE_URL=sqlite:///./storage/app.db

# CORS 配置
EKG_CORS_ORIGINS=http://127.0.0.1:3000,http://localhost:3000

# LLM 配置
EKG_DEFAULT_LLM_MODEL=deepseek-v4-pro
EKG_LLM_API_BASE=https://api.deepseek.com/v1
EKG_LLM_API_KEY=your_api_key_here
EKG_LLM_ALLOW_FAKE_FALLBACK=true  # 开发环境可用假数据

# Agent 配置
EKG_AGENT_CHECKPOINT_PATH=./storage/checkpoints.db  # 对话记忆持久化（SQLite）

# 管理员账户
EKG_AUTH_ADMIN_USERNAME=admin
EKG_AUTH_ADMIN_PASSWORD=admin123

# Milvus 向量数据库 (本地开发可跳过，生产需部署)
EKG_MILVUS_URI=http://localhost:19530
```

#### 前端 `.env.local`

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000/api/v1
```

## 🧪 测试

本项目包含完整的自动化测试套件，覆盖 API、前端页面、端到端流程和安全性测试。

### 运行测试

```bash
# 运行所有后端测试
cd backend
python -m pytest -q

# 运行前端 Playwright E2E 测试
cd ..
npx playwright test --config tests/e2e/playwright.config.js
```

### 测试覆盖

- ✅ **后端 API 测试** (28项) — 健康检查、认证、权限验证、文档处理、聊天问答
- ✅ **前端 Playwright E2E 测试** (16项) — 登录导航、上传处理、模型配置、Agent 对话、清理
- ✅ **安全测试** (8项) — SQL注入、XSS、输入验证

**测试结果**: 后端 28/28 + 前端 E2E 16/16 = 44/44 (100% 通过率)

## 🔐 权限模型

### 匿名用户
- ✅ 查看文档列表
- ✅ 发起问答
- ✅ 浏览知识图谱
- ✅ 查看模型设置（脱敏）

### 管理员
- ✅ 所有匿名用户权限
- ✅ 上传文档
- ✅ 触发文档处理
- ✅ 管理处理任务
- ✅ 修改系统设置

## 📖 API 文档

### 公开接口（匿名可访问）

```
GET    /api/v1/documents                     # 获取文档列表
POST   /api/v1/chat                          # 发起问答
GET    /api/v1/kg/search                     # 搜索知识图谱
GET    /api/v1/kg/graph                      # 获取图谱数据
GET    /api/v1/settings/models               # 获取模型设置
POST   /api/v1/chat/sessions                 # 创建聊天会话
GET    /api/v1/chat/sessions                 # 获取会话列表
GET    /api/v1/chat/sessions/{id}            # 获取会话历史（含消息）
DELETE /api/v1/chat/sessions/{id}            # 删除会话
POST   /api/v1/chat/sessions/{id}/messages   # 追加消息到会话
GET    /api/v1/chat/sessions/{id}/export     # 导出会话
```

### 管理员接口（需登录）

```
POST   /api/v1/auth/login                    # 登录
GET    /api/v1/auth/me                       # 获取当前用户
POST   /api/v1/auth/logout                   # 登出
POST   /api/v1/documents/upload              # 上传文档
POST   /api/v1/documents/{id}/process        # 处理文档
DELETE /api/v1/documents/{id}                # 删除文档
PUT    /api/v1/settings/models               # 更新设置
```

完整 API 文档: `http://127.0.0.1:8000/docs`

## 🐳 Docker 部署

项目支持两种 Docker 部署方式：

### 方式一：完整编排（推荐）

一键启动前端、后端、PostgreSQL 和 Milvus：

```bash
docker compose up -d
```

前端访问 `http://localhost:3000`，后端 API 访问 `http://localhost:8000/api/v1`。

### 方式二：仅数据库（本地开发）

```powershell
cd backend
docker compose -f docker-compose.postgres.yml up -d
```

修改 `.env` 中的数据库连接：

```env
EKG_DATABASE_URL=postgresql://user:password@localhost:5432/dbname
```

然后执行迁移：

```powershell
alembic upgrade head
```

### 独立构建

```bash
# 构建后端镜像
docker build -t enterprise-kg-backend ./backend

# 构建前端镜像
docker build -t enterprise-kg-frontend ./frontend
```

## 🔄 CI/CD 自动部署

项目内置了 GitHub Actions 工作流：

### CI (持续集成)
- **触发条件**: 推送或 PR 到 `main` 分支时自动运行
- **流程**: TypeScript 类型检查 → 前端构建 → Python 代码检查 → 后端测试 → Docker 镜像构建验证

### Deploy (自动部署)
- **触发条件**: 手动触发 (`workflow_dispatch`)
- **流程**: Docker 镜像构建 → 推送至 GitHub Container Registry → SSH 部署到远程服务器
- **前置条件**: 在 GitHub Secrets 中配置 `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`

## 🛠️ 开发指南

### 后端开发

```powershell
cd backend

# 运行测试
python -m pytest -q

# 创建数据库迁移
alembic revision --autogenerate -m "describe change"

# 应用迁移
alembic upgrade head
```

### 前端开发

```powershell
cd frontend

# 开发模式
npm run dev

# 构建生产版本
npm run build

# 运行生产版本
npm run start
```

## ❓ 常见问题

### 前端能打开，但聊天失败

检查：
- 后端服务是否运行
- `EKG_LLM_API_BASE` 和 `EKG_LLM_API_KEY` 是否正确
- 开发环境可设置 `EKG_LLM_ALLOW_FAKE_FALLBACK=true`

### 向量检索不可用（Milvus 未启动或不可达）

- **可以不用 Milvus**：系统检测不到 Milvus 时自动降级为词法检索，文档处理正常完成
- Docker 部署时，确保 Milvus 容器正常运行：`docker compose ps milvus`
- 本地开发无 Milvus 时，修改 `.env` 中 `EKG_MILVUS_URI` 指向正确的地址

### 数据库迁移失败

检查：
- Python 版本是否为 3.11
- `.env` 配置是否正确
- 数据库连接是否可用
- 是否执行了 `alembic upgrade head`

### 上传功能不可用

这是预期行为：
- 匿名用户只能查看和问答
- 需要管理员登录后才能上传和管理文档

## 📝 更新日志

### v0.6.0 (2026-05-01)
- 🎨 **前端 UI 重构** — 侧边栏导航 + 居中弹窗 + 全中文化
  - 260px IDE 风格垂直侧边栏替代原顶部工具栏（工作台 / 文档管理 / 系统设置）
  - 文档管理/系统设置从左右滑入抽屉改为居中自适应弹窗（max-width 1400px）
  - 弹窗内部标签导航：文档管理（上传 / 文档库 / 分类管理）、系统设置（同步管理 / 模型配置 / 检索配置）
  - 模型配置重构为 4 个独立区域卡片（聊天 Agent / 向量模型 / 重排序模型 / 系统），点击弹出 mini-modal 编辑
  - 移除左侧文档工作区，聊天 + 图谱双栏全宽
  - 全面中文化：~80 处英文标签、表头、按钮、提示文字翻译为中文
  - `normalizeSettings` 中 `||` 空值回填 Bug 修复（改为 `??`）
  - `extractApiError` 修复 API 错误对象 `[object Object]` 显示问题
- 🧪 **Playwright E2E 测试套件** — 16 个 Chromium 浏览器自动化测试
  - 场景1：登录与导航 (6 tests)
  - 场景2：上传并处理文档 (2 tests)
  - 场景3：模型配置验证 + `??` 修复回归 (4 tests)
  - 场景4：Agent 对话框 (3 tests)
  - 场景5：清理 (1 test)
  - 16/16 全部通过

### v0.5.0 (2026-05-01)
- 🤖 **LangGraph Agent 智能问答引擎** — 替代原确定性 ChatService 检索管线
  - LLM 自主决策调用 4 个工具（知识库搜索 / LightRAG 检索 / 知识图谱查询 / 文档列表）
  - SQLite Checkpointer 实现多轮对话记忆（thread_id = session_id）
  - LLM 调用 3 次重试 + 指数退避，Agent 异常自动降级至 ChatService
  - `extra_body` 仅 DeepSeek 后端时注入，兼容 OpenAI 等模型
  - SQLite WAL 模式 + recursion_limit=10 守卫
  - 嵌入维度校验、LightRAG 文档自动分离、`include_sources` 开关生效
  - 修复 Checkpoint 清理永久无效、`agent_checkpoint_path` 死配置、KG 单文档局限等 16 项问题
  - 28/28 测试全部通过，真实 DeepSeek API 端到端验证通过

### v0.4.0 (2026-04-29)
- ✅ **Milvus 向量数据库集成** — Embedding 存储从 JSON 字段迁移至 Milvus Standalone
  - HNSW + COSINE ANN 语义检索，替代全量加载+Python 手算余弦相似度
  - 按 Embedding 维度分 Collection（`document_chunks_{dim}d`），切换模型时自动隔离
  - LightRAG 同步启用 `MilvusVectorDBStorage`
  - 优雅降级：Milvus 不可用时自动切换词法检索 + 假数据回退
  - Docker Compose 新增 Milvus 独立服务
  - 测试套件 28/28 全部通过

### v0.3.0 (2026-04-28)
- ✅ **「Industrial Neuro-Syntax」前端 UI/UX 重构** — 全量界面翻新
  - 零圆角、高密度、IDE 风格的全新布局体系
  - Amber/Steel/Vantablack 工业感色板
  - 全屏边缘贴合驾驶舱（Cockpit）布局
  - 知识图谱节点由圆形改为锐利方形配色
  - 聊天消息从气泡拍平为全宽区块布局
- ✅ **聊天会话与历史记录** — `ChatSession`/`ChatMessage` 数据模型 + 完整 API
- ✅ **CI/CD 持续集成** — GitHub Actions 自动测试与代码检查
- ✅ **自动部署工作流** — Docker 镜像构建 + SSH 远程部署
- ✅ **Docker 完整编排** — `docker-compose.yml` 一键启动全栈服务
- ✅ **前后端独立 Dockerfile** — 支持单独构建与部署
- ✅ **更新界面截图** — 全部 6 张预览图已替换为新样式

### v0.2.0 (2026-04-27)
- ✅ 完整的自动化测试套件（24个测试，100%通过）
- ✅ 前端添加 data-testid 测试属性
- ✅ 测试数据工厂和清理工具
- ✅ 安全测试（SQL注入、XSS防护）
- ✅ 截图功能和测试报告

### v0.1.0
- 初始版本发布
- 基础文档管理和问答功能
- 知识图谱可视化

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题，请提交 Issue 或联系项目维护者。

---

**注意**: 本项目已针对 Windows 非 ASCII 路径做了兼容处理，建议使用 `http://127.0.0.1:3000` 访问。
