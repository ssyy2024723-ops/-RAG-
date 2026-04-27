const { Builder, By, until, Key } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');
const config = require('../config');
const { sleep, takeScreenshot } = require('../utils/helpers');

class IntegrationTests {
  constructor() {
    this.driver = null;
    this.results = [];
    this.authToken = null;
    this.uploadedDocId = null;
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

  async testFullWorkflow() {
    await this.driver.get(config.frontend.baseUrl);
    await sleep(2000);
    
    const loginButtons = await this.driver.findElements(By.xpath("//*[contains(text(), '登录') or contains(text(), 'Login')]"));
    if (loginButtons.length > 0) {
      await loginButtons[0].click();
      await sleep(1000);
      
      const usernameInput = await this.driver.wait(
        until.elementLocated(By.css('input[type="text"], input[name="username"]')),
        config.timeouts.elementWait
      );
      await usernameInput.sendKeys(config.admin.username);
      
      const passwordInput = await this.driver.findElement(By.css('input[type="password"], input[name="password"]'));
      await passwordInput.sendKeys(config.admin.password);
      
      await sleep(500);
      
      const submitButtons = await this.driver.findElements(By.css('button[type="submit"]'));
      if (submitButtons.length > 0) {
        await submitButtons[0].click();
      } else {
        await passwordInput.sendKeys(Key.RETURN);
      }
      
      await sleep(3000);
    }
    
    await this.driver.get(config.frontend.baseUrl);
    await sleep(2000);
    
    const textareas = await this.driver.findElements(By.css('textarea'));
    if (textareas.length === 0) {
      throw new Error('未找到聊天输入框');
    }
    
    await textareas[0].sendKeys(config.testData.chatQuestion);
    await sleep(500);
    
    const sendButtons = await this.driver.findElements(By.xpath("//*[contains(text(), '发送') or contains(text(), 'Send')]"));
    if (sendButtons.length > 0) {
      await sendButtons[0].click();
      await sleep(5000);
    }
  }

  async testAnonymousChatFlow() {
    await this.driver.get(config.frontend.baseUrl);
    await sleep(2000);
    
    const textareas = await this.driver.findElements(By.css('textarea'));
    if (textareas.length === 0) {
      throw new Error('未找到聊天输入框');
    }
    
    await textareas[0].sendKeys('你好，这是一个测试问题');
    await sleep(500);
    
    const sendButtons = await this.driver.findElements(By.xpath("//*[contains(text(), '发送') or contains(text(), 'Send')]"));
    if (sendButtons.length > 0) {
      await sendButtons[0].click();
      await sleep(3000);
    }
  }

  async runAll() {
    console.log('\n========== 端到端集成测试 ==========');
    
    await this.setup();
    
    try {
      await this.runTest('完整工作流测试（登录+问答）', () => this.testFullWorkflow());
      await this.runTest('匿名用户问答流程', () => this.testAnonymousChatFlow());
    } finally {
      await this.teardown();
    }
    
    return this.results;
  }
}

module.exports = IntegrationTests;
