# 测试文档索引

本目录包含完整的自动化测试套件和相关文档。

## 📊 测试统计

- **总测试数**: 24
- **通过**: 24
- **失败**: 0
- **通过率**: 100%

## 📁 目录结构

```
tests/
├── api/                          # API 测试
│   └── backend-tests.js         # 后端 API 测试（6项）
├── e2e/                          # 端到端测试
│   ├── anonymous-user-tests.js  # 匿名用户测试（4项）
│   └── admin-user-tests.js      # 管理员测试（4项）
├── integration/                  # 集成测试
│   └── integration-tests.js     # 端到端集成测试（2项）
├── security/                     # 安全测试
│   └── error-scenario-tests.js  # 错误场景和安全测试（8项）
├── utils/                        # 测试工具
│   ├── config.js                # 测试配置
│   ├── helpers.js               # 测试辅助函数
│   ├── test-data.js             # 测试数据工厂
│   └── cleanup.js               # 清理工具
├── screenshots/                  # 测试截图
│   ├── 01-homepage.png
│   ├── 02-documents.png
│   ├── 03-knowledge-graph.png
│   ├── 04-settings.png
│   ├── 05-login-menu.png
│   └── 06-login-modal.png
├── run-all-tests.js             # 运行所有测试
├── run-api-tests.js             # 仅运行 API 测试
├── run-e2e-tests.js             # 仅运行 E2E 测试
├── capture-screenshots.js       # 截图工具
├── COMPLETION_SUMMARY.md        # 测试框架完善总结
└── README.md                    # 本文档
```

## 🚀 快速开始

### 前置条件

1. 后端服务运行在 `http://127.0.0.1:8000`
2. 前端服务运行在 `http://127.0.0.1:3000`
3. 已安装依赖：
   ```bash
   npm install
   ```

### 运行测试

```bash
# 运行所有测试（推荐）
npm test

# 仅运行 API 测试（快速，约 1 秒）
npm run test:api

# 仅运行 E2E 测试（较慢，约 45 秒）
npm run test:e2e
```

### 生成截图

```bash
node tests/capture-screenshots.js
```

截图将保存到 `tests/screenshots/` 目录。

## 📋 测试覆盖

### 1. 后端 API 测试 (6项)

- ✅ 健康检查
- ✅ 获取文档列表（匿名）
- ✅ 获取模型设置（匿名）
- ✅ 管理员登录
- ✅ 获取当前用户信息
- ✅ 未授权访问测试

### 2. 匿名用户前端测试 (4项)

- ✅ 访问首页
- ✅ 访问文档页面
- ✅ 访问知识图谱页面
- ✅ 检查聊天界面

### 3. 管理员前端测试 (4项)

- ✅ 管理员登录
- ✅ 访问文档管理页面
- ✅ 访问设置页面
- ✅ 检查文档上传界面

### 4. 端到端集成测试 (2项)

- ✅ 完整工作流测试（登录+问答）
- ✅ 匿名用户问答流程

### 5. 安全和错误场景测试 (8项)

- ✅ 无效登录凭证
- ✅ 空凭证登录
- ✅ 缺少认证令牌
- ✅ 无效文档ID
- ✅ SQL注入防护
- ✅ XSS防护
- ✅ 超长输入处理
- ✅ Unicode字符处理

## 🛠️ 测试工具

### 测试数据工厂 (`utils/test-data.js`)

生成测试数据：
- `createTestDocument()` - 创建测试文档对象
- `createTestTextFile()` - 创建临时文本文件
- `createTestMarkdownFile()` - 创建临时 Markdown 文件
- `cleanupTempFiles()` - 清理临时文件

### 清理工具 (`utils/cleanup.js`)

管理测试数据：
- `cleanupTestDocuments()` - 清理测试文档
- `waitForDocumentReady()` - 等待文档处理完成
- `uploadTestDocument()` - 上传测试文档

## 📊 测试报告

测试完成后会生成 `test-report.md`，包含：
- 测试统计（总数、通过、失败、通过率）
- 每个测试的状态和耗时
- 失败测试的错误信息

## 🎯 测试最佳实践

### 使用 data-testid

前端关键元素已添加 `data-testid` 属性：

```tsx
<button data-testid="account-trigger">账户</button>
<button data-testid="login-button">登录</button>
<input data-testid="username-input" />
```

测试中使用：

```javascript
const trigger = await driver.findElement(By.css('[data-testid="account-trigger"]'));
```

## 📚 相关文档

- **COMPLETION_SUMMARY.md** - 测试框架完善总结
- **IMPROVEMENTS.md** - 改进建议
- **../README.md** - 项目主文档

---

**维护者**: 如有问题请查看 `COMPLETION_SUMMARY.md` 或提交 Issue。
