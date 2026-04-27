# 企业级知识图谱

一个基于 `FastAPI + Next.js` 的知识图谱与文档问答项目，支持文档上传、智能问答、知识图谱可视化。

![首页](tests/screenshots/01-homepage.png)

## ✨ 主要特性

- 📄 **文档管理**：支持多种格式文档上传与处理（RAG / LightRAG）
- 💬 **智能问答**：基于文档内容的上下文检索与回答
- 🕸️ **知识图谱**：可视化知识图谱浏览、实体搜索、节点聚焦
- ⚙️ **灵活配置**：支持模型、检索、图谱参数自定义
- 🔐 **权限管理**：匿名访问 + 管理员后台双模式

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
- **SQLAlchemy 2** - ORM 数据库操作
- **Alembic** - 数据库迁移
- **Pydantic 2** - 数据验证
- **SQLite / PostgreSQL** - 数据存储
- **LightRAG** - 知识图谱构建

### 前端
- **Next.js 16** - React 框架
- **React 19** - UI 库

## 📁 目录结构

```text
.
├── backend/              # 后端服务
│   ├── alembic/         # 数据库迁移
│   ├── app/             # 应用代码
│   ├── tests/           # 后端测试
│   └── requirements.txt
├── frontend/            # 前端应用
│   ├── src/
│   │   ├── app/        # Next.js 页面
│   │   ├── components/ # React 组件
│   │   └── lib/        # 工具库
│   └── package.json
└── tests/              # E2E 测试
    ├── api/            # API 测试
    ├── e2e/            # 端到端测试
    ├── security/       # 安全测试
    └── screenshots/    # 测试截图
```

## 🚀 快速开始

### 环境要求

- Python `3.11`
- Node.js `>= 20.9.0`
- (可选) Docker - 用于 PostgreSQL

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
EKG_LLM_API_BASE=https://api.openai.com/v1
EKG_LLM_API_KEY=your_api_key_here
EKG_LLM_ALLOW_FAKE_FALLBACK=true  # 开发环境可用假数据

# 管理员账户
EKG_AUTH_ADMIN_USERNAME=admin
EKG_AUTH_ADMIN_PASSWORD=admin123
```

#### 前端 `.env.local`

```env
NEXT_PUBLIC_API_BASE=http://localhost:8000/api/v1
```

## 🧪 测试

本项目包含完整的自动化测试套件，覆盖 API、前端页面、端到端流程和安全性测试。

### 运行测试

```bash
# 运行所有测试
npm test

# 仅运行 API 测试
npm run test:api

# 仅运行 E2E 测试
npm run test:e2e
```

### 测试覆盖

- ✅ **后端 API 测试** (6项) - 健康检查、认证、权限验证
- ✅ **前端页面测试** (8项) - 页面渲染、用户交互
- ✅ **端到端集成测试** (2项) - 完整业务流程
- ✅ **安全测试** (8项) - SQL注入、XSS、输入验证

**测试结果**: 24/24 通过 (100% 通过率)

详细测试文档见 `tests/COMPLETION_SUMMARY.md`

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
GET  /api/v1/documents          # 获取文档列表
POST /api/v1/chat               # 发起问答
GET  /api/v1/kg/search          # 搜索知识图谱
GET  /api/v1/kg/graph           # 获取图谱数据
GET  /api/v1/settings/models    # 获取模型设置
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

### 使用 PostgreSQL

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
