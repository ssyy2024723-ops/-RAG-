const config = require('../config');
const { testDataSets } = require('../utils/test-data');

class ErrorScenarioTests {
  constructor() {
    this.results = [];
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

  async testInvalidLogin() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: 'invalid_user',
        password: 'wrong_password'
      })
    });
    
    if (response.status !== 401 && response.status !== 403) {
      throw new Error(`Expected 401/403, got ${response.status}`);
    }
  }

  async testEmptyCredentials() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: '',
        password: ''
      })
    });
    
    if (response.ok) {
      throw new Error('Empty credentials should not be accepted');
    }
  }

  async testMissingAuthToken() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents/upload`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
    
    if (response.status !== 401 && response.status !== 403) {
      throw new Error(`Expected 401/403 for missing auth, got ${response.status}`);
    }
  }

  async testInvalidDocumentId() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents/invalid-id-12345`);
    
    if (response.status !== 404 && response.status !== 405) {
      throw new Error(`Expected 404/405 for invalid document ID, got ${response.status}`);
    }
  }

  async testSQLInjectionAttempt() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents?name=${encodeURIComponent(testDataSets.edgeCases.sqlInjection)}`);
    
    if (!response.ok && response.status !== 400) {
      throw new Error(`Unexpected error handling SQL injection attempt: ${response.status}`);
    }
  }

  async testXSSAttempt() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents?name=${encodeURIComponent(testDataSets.edgeCases.xss)}`);
    
    if (!response.ok && response.status !== 400) {
      throw new Error(`Unexpected error handling XSS attempt: ${response.status}`);
    }
  }

  async testVeryLongInput() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents?name=${encodeURIComponent(testDataSets.edgeCases.veryLongString.substring(0, 1000))}`);
    
    if (response.status === 500) {
      throw new Error('Server error on long input - should handle gracefully');
    }
  }

  async testUnicodeHandling() {
    const response = await fetch(`${config.backend.baseUrl}${config.backend.apiPrefix}/documents?name=${encodeURIComponent(testDataSets.edgeCases.unicode)}`);
    
    if (!response.ok && response.status !== 404) {
      throw new Error(`Unicode handling failed: ${response.status}`);
    }
  }

  async runAll() {
    console.log('\n========== 错误场景测试 ==========');
    
    await this.runTest('无效登录凭证', () => this.testInvalidLogin());
    await this.runTest('空凭证登录', () => this.testEmptyCredentials());
    await this.runTest('缺少认证令牌', () => this.testMissingAuthToken());
    await this.runTest('无效文档ID', () => this.testInvalidDocumentId());
    await this.runTest('SQL注入防护', () => this.testSQLInjectionAttempt());
    await this.runTest('XSS防护', () => this.testXSSAttempt());
    await this.runTest('超长输入处理', () => this.testVeryLongInput());
    await this.runTest('Unicode字符处理', () => this.testUnicodeHandling());
    
    return this.results;
  }
}

module.exports = ErrorScenarioTests;
