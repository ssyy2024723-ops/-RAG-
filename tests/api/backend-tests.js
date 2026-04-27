const { Builder, By, until } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');
const config = require('../config');
const { sleep, takeScreenshot, formatError } = require('../utils/helpers');

class BackendAPITests {
  constructor() {
    this.baseUrl = config.backend.baseUrl + config.backend.apiPrefix;
    this.results = [];
    this.authToken = null;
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
      const errorMsg = formatError(error);
      this.results.push({ name, status: 'failed', duration, error: errorMsg });
      console.log(`❌ 失败: ${errorMsg}`);
    }
  }

  async testHealthCheck() {
    const response = await fetch(`${config.backend.baseUrl}/`);
    if (!response.ok) {
      throw new Error(`Health check failed: ${response.status}`);
    }
    const data = await response.json();
    if (!data.message) {
      throw new Error(`Unexpected response: ${JSON.stringify(data)}`);
    }
  }

  async testGetDocuments() {
    const response = await fetch(`${this.baseUrl}/documents`);
    if (!response.ok) {
      throw new Error(`Get documents failed: ${response.status}`);
    }
    const data = await response.json();
    if (!Array.isArray(data.items) && !Array.isArray(data)) {
      throw new Error(`Documents response is not an array: ${JSON.stringify(data)}`);
    }
  }

  async testGetModelsSettings() {
    const response = await fetch(`${this.baseUrl}/settings/models`);
    if (!response.ok) {
      throw new Error(`Get models settings failed: ${response.status}`);
    }
    await response.json();
  }

  async testAdminLogin() {
    const response = await fetch(`${this.baseUrl}/auth/login`, {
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
    if (!data.access_token) {
      throw new Error('No access token in login response');
    }
    
    this.authToken = data.access_token;
  }

  async testGetCurrentUser() {
    if (!this.authToken) {
      throw new Error('No auth token available');
    }
    
    const response = await fetch(`${this.baseUrl}/auth/me`, {
      headers: { 'Authorization': `Bearer ${this.authToken}` }
    });
    
    if (!response.ok) {
      throw new Error(`Get current user failed: ${response.status}`);
    }
    
    const data = await response.json();
    const username = data.user?.username || data.username;
    if (!username) {
      throw new Error(`No username in response: ${JSON.stringify(data)}`);
    }
    if (username !== config.admin.username) {
      throw new Error(`Unexpected username: ${username}, expected: ${config.admin.username}`);
    }
  }

  async testUnauthorizedAccess() {
    const response = await fetch(`${this.baseUrl}/documents/upload`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
    
    if (response.status !== 401 && response.status !== 403) {
      throw new Error(`Expected 401/403, got ${response.status}`);
    }
  }

  async runAll() {
    console.log('\n========== 后端 API 测试 ==========');
    
    await this.runTest('健康检查', () => this.testHealthCheck());
    await this.runTest('获取文档列表（匿名）', () => this.testGetDocuments());
    await this.runTest('获取模型设置（匿名）', () => this.testGetModelsSettings());
    await this.runTest('管理员登录', () => this.testAdminLogin());
    await this.runTest('获取当前用户信息', () => this.testGetCurrentUser());
    await this.runTest('未授权访问测试', () => this.testUnauthorizedAccess());
    
    return this.results;
  }
}

module.exports = BackendAPITests;
