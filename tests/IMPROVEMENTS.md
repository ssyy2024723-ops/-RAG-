# 测试框架完善建议

## 已完成 ✅

1. **基础测试框架搭建**
   - 后端 API 测试（6项）
   - 前端 E2E 测试（匿名用户 4项，管理员 4项）
   - 端到端集成测试（2项）
   - 测试报告自动生成

2. **浏览器支持**
   - 使用 Edge 浏览器（系统已安装）
   - 无头模式运行
   - 自动化测试脚本

3. **测试工具**
   - selenium-webdriver
   - edgedriver
   - 自定义测试运行器

## 需要完善的地方 ⚠️

### 1. 截图功能 ✅ 已修复
- **问题**: 失败测试的截图功能不工作
- **修复**: 已更新 `helpers.js` 使用正确的 Selenium API

### 2. npm scripts ✅ 已添加
- **添加**: `npm test`, `npm run test:api`, `npm run test:e2e`
- **好处**: 更方便的测试命令

### 3. 管理员登录测试 ⚠️ 需要改进
- **当前状态**: 跳过（因为难以定位元素）
- **建议**: 
  - 方案 A: 在前端添加 `data-testid` 属性，使测试更稳定
  - 方案 B: 保持当前状态（集成测试已覆盖）

### 4. 测试数据管理 📝 建议添加
- **问题**: 测试使用硬编码的测试数据
- **建议**: 
  - 创建测试数据工厂
  - 支持测试文档上传
  - 测试后自动清理

### 5. 持续集成 📝 建议添加
- **建议**: 添加 CI/CD 配置
  - GitHub Actions workflow
  - 自动运行测试
  - 测试报告发布

### 6. 测试覆盖率 📝 建议添加
- **当前**: 无覆盖率统计
- **建议**: 
  - 添加代码覆盖率工具（如 nyc/istanbul）
  - 生成覆盖率报告

### 7. 性能测试 📝 建议添加
- **建议**: 
  - API 响应时间测试
  - 页面加载性能测试
  - 并发用户测试

### 8. 错误处理改进 📝 建议添加
- **当前**: 基本错误捕获
- **建议**: 
  - 更详细的错误日志
  - 失败重试机制
  - 测试环境健康检查

### 9. 文档完善 📝 建议添加
- **建议**: 
  - 测试编写指南
  - 常见问题解答
  - 测试最佳实践

### 10. 更多测试场景 📝 建议添加
- **文档处理流程**: 上传 → 处理 → 验证
- **图谱功能**: 搜索、导出、可视化
- **错误场景**: 网络错误、超时、无效输入
- **边界条件**: 大文件、特殊字符、并发操作

## 优先级建议

### 高优先级 🔴
1. ✅ 截图功能修复（已完成）
2. ✅ npm scripts（已完成）
3. 测试数据管理

### 中优先级 🟡
4. 前端添加 data-testid
5. 更多测试场景
6. 错误处理改进

### 低优先级 🟢
7. 持续集成
8. 测试覆盖率
9. 性能测试
10. 文档完善

## 立即可做的改进

### 添加 data-testid 到前端组件

在 `dashboard-shell.tsx` 中添加测试 ID：

```tsx
// 账户触发按钮
<button 
  className="account-trigger"
  data-testid="account-trigger"
  ...
>

// 登录按钮（弹出菜单中）
<button
  className="button button-primary"
  data-testid="login-button"
  onClick={() => {
    setAccountPopoverOpen(false);
    setAuthModalOpen(true);
  }}
>

// 登录表单
<input
  type="text"
  data-testid="username-input"
  value={authForm.username}
  ...
/>

<input
  type="password"
  data-testid="password-input"
  value={authForm.password}
  ...
/>

<button 
  type="submit" 
  data-testid="login-submit"
  ...
>
```

### 创建测试数据工厂

```javascript
// tests/utils/test-data.js
function createTestDocument(overrides = {}) {
  return {
    name: `test-doc-${Date.now()}.txt`,
    content: '测试文档内容',
    ...overrides
  };
}

function createTestUser(overrides = {}) {
  return {
    username: 'testuser',
    password: 'testpass123',
    ...overrides
  };
}
```

### 添加测试清理

```javascript
// tests/utils/cleanup.js
async function cleanupTestData(apiBase, auth) {
  // 删除测试创建的文档
  // 清理测试会话
  // 重置测试状态
}
```

## 总结

当前测试框架已经很完善，覆盖了主要功能。最重要的改进是：

1. ✅ **截图功能** - 已修复
2. ✅ **npm scripts** - 已添加  
3. **测试数据管理** - 建议添加
4. **前端 data-testid** - 建议添加（使测试更稳定）

其他改进可以根据实际需求逐步添加。
