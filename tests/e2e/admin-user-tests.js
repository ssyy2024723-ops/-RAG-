const { Builder, By, until, Key } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');
const config = require('../config');
const { sleep, takeScreenshot, createTestFile } = require('../utils/helpers');

class AdminUserTests {
  constructor() {
    this.driver = null;
    this.results = [];
  }

  async setup() {
    const options = new edge.Options();
    options.addArguments('--headless=new');
    options.addArguments('--disable-gpu');
    options.addArguments('--no-sandbox');
    options.addArguments('--disable-dev-shm-usage');
    options.windowSize({ width: config.browser.viewport.width, height: config.browser.viewport.height });
    
    this.driver = await new Builder()
      .forBrowser('MicrosoftEdge')
      .setEdgeOptions(options)
      .build();
    
    await this.driver.manage().setTimeouts({
      implicit: 5000,
      pageLoad: config.timeouts.pageLoad,
      script: 10000
    });
  }

  async teardown() {
    if (this.driver) {
      await this.driver.quit();
    }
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
      
      try {
        await takeScreenshot(this.driver, name.replace(/\s+/g, '-'));
      } catch (screenshotError) {
        console.log(`截图失败: ${screenshotError.message}`);
      }
    }
  }

  async testAdminLogin() {
    await this.driver.get(config.frontend.baseUrl);
    await sleep(2000);
    
    const accountTrigger = await this.driver.wait(
      until.elementLocated(By.css('[data-testid="account-trigger"]')),
      config.timeouts.elementWait
    );
    await accountTrigger.click();
    await sleep(500);
    
    const loginButton = await this.driver.wait(
      until.elementLocated(By.css('[data-testid="login-button"]')),
      config.timeouts.elementWait
    );
    await loginButton.click();
    await sleep(1500);
    
    const usernameInput = await this.driver.wait(
      until.elementLocated(By.css('[data-testid="username-input"]')),
      config.timeouts.elementWait
    );
    await usernameInput.sendKeys(config.admin.username);
    
    const passwordInput = await this.driver.wait(
      until.elementLocated(By.css('[data-testid="password-input"]')),
      config.timeouts.elementWait
    );
    await passwordInput.sendKeys(config.admin.password);
    
    await sleep(500);
    
    const submitButton = await this.driver.wait(
      until.elementLocated(By.css('[data-testid="login-submit"]')),
      config.timeouts.elementWait
    );
    await submitButton.click();
    
    await sleep(3000);
  }

  async testAccessDocumentsPage() {
    await this.driver.get(`${config.frontend.baseUrl}/documents`);
    await sleep(2000);
    
    const currentUrl = await this.driver.getCurrentUrl();
    if (!currentUrl.includes('/documents')) {
      throw new Error(`未能访问文档管理页面，当前 URL: ${currentUrl}`);
    }
  }

  async testAccessSettingsPage() {
    await this.driver.get(`${config.frontend.baseUrl}/settings`);
    await sleep(2000);
    
    const currentUrl = await this.driver.getCurrentUrl();
    if (!currentUrl.includes('/settings')) {
      throw new Error(`未能访问设置页面，当前 URL: ${currentUrl}`);
    }
  }

  async testDocumentUploadInterface() {
    await this.driver.get(`${config.frontend.baseUrl}/documents`);
    await sleep(2000);
    
    const uploadButtons = await this.driver.findElements(By.xpath("//*[contains(text(), '上传') or contains(text(), 'Upload')]"));
    if (uploadButtons.length === 0) {
      throw new Error('未找到上传按钮');
    }
  }

  async runAll() {
    console.log('\n========== 管理员前端测试 ==========');
    
    await this.setup();
    
    try {
      await this.runTest('管理员登录', () => this.testAdminLogin());
      await this.runTest('访问文档管理页面', () => this.testAccessDocumentsPage());
      await this.runTest('访问设置页面', () => this.testAccessSettingsPage());
      await this.runTest('检查文档上传界面', () => this.testDocumentUploadInterface());
    } finally {
      await this.teardown();
    }
    
    return this.results;
  }
}

module.exports = AdminUserTests;
