const fs = require('fs');
const path = require('path');

/**
 * 测试数据工厂 - 创建各种测试数据
 */

// 生成唯一ID
function generateId() {
  return `test-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

// 创建测试文档数据
function createTestDocument(overrides = {}) {
  return {
    name: `test-doc-${Date.now()}.txt`,
    content: '这是一个测试文档的内容。\n用于自动化测试。',
    fileType: 'txt',
    ...overrides
  };
}

// 创建测试用户数据
function createTestUser(overrides = {}) {
  return {
    username: `testuser_${Date.now()}`,
    password: 'TestPass123!',
    ...overrides
  };
}

// 创建测试聊天问题
function createTestQuestion(overrides = {}) {
  return {
    question: '什么是知识图谱？',
    expectedKeywords: ['知识', '图谱'],
    ...overrides
  };
}

// 创建临时测试文件
function createTempFile(filename, content) {
  const tempDir = path.join(__dirname, '..', 'temp');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }
  
  const filepath = path.join(tempDir, filename);
  fs.writeFileSync(filepath, content, 'utf8');
  return filepath;
}

// 创建测试文本文件
function createTestTextFile(overrides = {}) {
  const filename = overrides.filename || `test-${Date.now()}.txt`;
  const content = overrides.content || `测试文档内容
这是一个用于自动化测试的文档。
创建时间: ${new Date().toISOString()}

内容包括：
1. 测试数据
2. 示例文本
3. 验证信息
`;
  
  return createTempFile(filename, content);
}

// 创建测试 Markdown 文件
function createTestMarkdownFile(overrides = {}) {
  const filename = overrides.filename || `test-${Date.now()}.md`;
  const content = overrides.content || `# 测试文档

## 简介
这是一个测试用的 Markdown 文档。

## 内容
- 项目 1
- 项目 2
- 项目 3

## 代码示例
\`\`\`javascript
console.log('Hello, Test!');
\`\`\`

创建时间: ${new Date().toISOString()}
`;
  
  return createTempFile(filename, content);
}

// 创建测试 JSON 文件
function createTestJsonFile(overrides = {}) {
  const filename = overrides.filename || `test-${Date.now()}.json`;
  const data = overrides.data || {
    title: '测试数据',
    description: '用于自动化测试',
    timestamp: new Date().toISOString(),
    items: [
      { id: 1, name: '项目1' },
      { id: 2, name: '项目2' }
    ]
  };
  
  const content = JSON.stringify(data, null, 2);
  return createTempFile(filename, content);
}

// 清理临时文件
function cleanupTempFiles() {
  const tempDir = path.join(__dirname, '..', 'temp');
  if (fs.existsSync(tempDir)) {
    const files = fs.readdirSync(tempDir);
    for (const file of files) {
      fs.unlinkSync(path.join(tempDir, file));
    }
    console.log(`已清理 ${files.length} 个临时文件`);
  }
}

// 清理测试截图（保留最近N个）
function cleanupOldScreenshots(keepCount = 10) {
  const screenshotDir = path.join(__dirname, '..', 'screenshots');
  if (!fs.existsSync(screenshotDir)) return;
  
  const files = fs.readdirSync(screenshotDir)
    .filter(f => f.endsWith('.png'))
    .map(f => ({
      name: f,
      path: path.join(screenshotDir, f),
      time: fs.statSync(path.join(screenshotDir, f)).mtime.getTime()
    }))
    .sort((a, b) => b.time - a.time);
  
  if (files.length > keepCount) {
    const toDelete = files.slice(keepCount);
    for (const file of toDelete) {
      fs.unlinkSync(file.path);
    }
    console.log(`已清理 ${toDelete.length} 个旧截图`);
  }
}

// 测试数据集合
const testDataSets = {
  // 简单问题
  simpleQuestions: [
    '你好',
    '什么是知识图谱？',
    '如何使用这个系统？'
  ],
  
  // 复杂问题
  complexQuestions: [
    '请详细解释知识图谱的构建过程和应用场景',
    '比较不同的文档索引方法的优缺点',
    '如何优化大规模文档的检索性能？'
  ],
  
  // 边界情况
  edgeCases: {
    emptyString: '',
    veryLongString: 'a'.repeat(10000),
    specialChars: '!@#$%^&*()_+-=[]{}|;:\'",.<>?/~`',
    unicode: '你好世界 🌍 こんにちは مرحبا',
    sqlInjection: "'; DROP TABLE users; --",
    xss: '<script>alert("XSS")</script>'
  }
};

module.exports = {
  generateId,
  createTestDocument,
  createTestUser,
  createTestQuestion,
  createTempFile,
  createTestTextFile,
  createTestMarkdownFile,
  createTestJsonFile,
  cleanupTempFiles,
  cleanupOldScreenshots,
  testDataSets
};
