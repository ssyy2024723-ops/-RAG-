const config = require('../config');
const { createTestTextFile, cleanupTempFiles } = require('../utils/test-data');
const { uploadTestDocument, processDocument, waitForDocumentReady, cleanupTestDocuments } = require('../utils/cleanup');

class DocumentWorkflowTests {
  constructor() {
    this.results = [];
    this.authToken = null;
    this.uploadedDocId = null;
  }

  async runTest(name, testFn) {
    const startTime = Date.now();
    console.log(`\n运行测试: ${name}`);
    
    try {
      await testFn();
      const duration = Date.now() - startTime;
      this.results.push({ name, status: 'passed', duration });
      console.log(`✅ 通过 (${duration}ms)`);
    } catch (error) {
      const duration = Date.now() - startTime;
      this.results.push({ name, status: 'failed', duration, error: error.message });
      console.log(`❌ 失败: ${error.message}`);
    }
  }

  async testAdminLogin() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: config.admin.username,
        password: config.admin.password
      })
    });
    
    if (!response.ok) {
      throw new Error(`Login failed: ${response.status}`);
    }
    
    const data = await response.json();
    this.authToken = data.access_token;
  }

  async testDocumentUpload() {
    const filepath = createTestTextFile({
      filename: `test-upload-${Date.now()}.txt`,
      content: '这是一个测试文档，用于验证文档上传功能。\n包含一些测试内容。'
    });
    
    try {
      const result = await uploadTestDocument(
        config.backend.baseUrl + config.backend.apiPrefix,
        { accessToken: this.authToken },
        filepath
      );
      
      this.uploadedDocId = result.id || result.document_id;
      
      if (!this.uploadedDocId) {
        throw new Error('上传响应中没有文档 ID');
      }
    } finally {
      cleanupTempFiles();
    }
  }

  async testDocumentProcessing() {
    if (!this.uploadedDocId) {
      throw new Error('没有可处理的文档 ID');
    }
    
    await processDocument(
      config.backend.baseUrl + config.backend.apiPrefix,
      { accessToken: this.authToken },
      this.uploadedDocId,
      'rag'
    );
    
    const result = await waitForDocumentReady(
      config.backend.baseUrl + config.backend.apiPrefix,
      this.uploadedDocId,
      60000
    );
    
    if (!result.success) {
      throw new Error(result.error || '文档处理失败');
    }
  }

  async testCleanup() {
    const count = await cleanupTestDocuments(
      config.backend.baseUrl + config.backend.apiPrefix,
      { accessToken: this.authToken }
    );
    
    console.log(`清理了 ${count} 个测试文档`);
  }

  async runAll() {
    console.log('\n========== 文档工作流测试 ==========');
    
    try {
      await this.runTest('管理员登录（文档测试）', () => this.testAdminLogin());
      await this.runTest('文档上传', () => this.testDocumentUpload());
      await this.runTest('文档处理', () => this.testDocumentProcessing());
      await this.runTest('清理测试数据', () => this.testCleanup());
    } catch (error) {
      console.error('文档工作流测试失败:', error.message);
    }
    
    return this.results;
  }
}

module.exports = DocumentWorkflowTests;
