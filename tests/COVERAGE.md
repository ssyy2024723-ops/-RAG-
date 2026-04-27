# 测试覆盖率配置

## 安装

```bash
npm install --save-dev c8
```

## 运行测试覆盖率

```bash
# 运行测试并生成覆盖率报告
npm run test:coverage
```

## 覆盖率报告

覆盖率报告将生成在 `coverage/` 目录：

- `coverage/index.html` - HTML 格式报告（推荐）
- `coverage/lcov.info` - LCOV 格式（用于 CI/CD）
- `coverage/coverage-summary.json` - JSON 摘要

## 查看报告

```bash
# Windows
start coverage/index.html

# macOS
open coverage/index.html

# Linux
xdg-open coverage/index.html
```

## 覆盖率配置

在 `package.json` 中配置 c8：

```json
{
  "c8": {
    "reporter": ["text", "html", "lcov"],
    "exclude": [
      "node_modules/**",
      "tests/**",
      "coverage/**",
      "**/*.test.js",
      "**/*.spec.js"
    ],
    "all": true,
    "check-coverage": true,
    "lines": 80,
    "functions": 80,
    "branches": 80,
    "statements": 80
  }
}
```

## 覆盖率目标

| 指标 | 目标 | 当前 |
|------|------|------|
| 语句覆盖率 | 80% | - |
| 分支覆盖率 | 80% | - |
| 函数覆盖率 | 80% | - |
| 行覆盖率 | 80% | - |

## CI/CD 集成

### GitHub Actions

```yaml
- name: Run tests with coverage
  run: npm run test:coverage

- name: Upload coverage to Codecov
  uses: codecov/codecov-action@v3
  with:
    files: ./coverage/lcov.info
```

### Gitee Go

```yaml
- npm run test:coverage
- cat coverage/coverage-summary.json
```

## 注意事项

1. **覆盖率不是唯一指标**
   - 高覆盖率不等于高质量测试
   - 关注测试的有效性，而不仅仅是覆盖率数字

2. **排除不必要的文件**
   - 配置文件
   - 测试文件本身
   - 第三方库

3. **持续改进**
   - 定期检查覆盖率报告
   - 为未覆盖的关键代码添加测试
   - 在 PR 中要求覆盖率不降低

## 覆盖率徽章

可以在 README 中添加覆盖率徽章：

```markdown
![Coverage](https://img.shields.io/badge/coverage-80%25-green)
```

## 相关文档

- [c8 文档](https://github.com/bcoe/c8)
- [Istanbul 文档](https://istanbul.js.org/)
- [测试最佳实践](tests/README.md)
