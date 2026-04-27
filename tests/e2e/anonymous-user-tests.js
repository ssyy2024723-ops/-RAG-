const { Builder, By, until } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');
const config = require('../config');
const { sleep, takeScreenshot } = require('../utils/helpers');

class AnonymousUserTests {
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
    options.addArguments('--disable-extensions');
    options.addArguments('--disable-software-rasterizer');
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

  async testHomePage() {
    await this.driver.get(config.frontend.baseUrl);
    await sleep(1000);
    
    const title = await this.driver.getTitle();
    if (!title) {
      throw new Error('页面标题为空');
    }
  }

  async testDocumentsPage() {
    await this.driver.get(`${config.frontend.baseUrl}/documents`);
    await sleep(1000);
    
    const currentUrl = await this.driver.getCurrentUrl();
    if (!currentUrl.includes('/documents')) {
      throw new Error(`未能访问文档页面，当前 URL: ${currentUrl}`);
    }
  }

  async testKnowledgeGraphPage() {
    await this.driver.get(`${config.frontend.baseUrl}/kg`);
    await sleep(1000);
    
    const currentUrl = await this.driver.getCurrentUrl();
    if (!currentUrl.includes('/kg')) {
      throw new Error(`未能访问图谱页面，当前 URL: ${currentUrl}`);
    }
  }

  async testChatInterface() {
    await this.driver.get(config.frontend.baseUrl);
    await sleep(1000);
    
    const textareas = await this.driver.findElements(By.css('textarea'));
    if (textareas.length === 0) {
      throw new Error('未找到聊天输入框');
    }
  }

  async runAll() {
    console.log('\n========== 匿名用户前端测试 ==========');
    
    await this.setup();
    
    try {
      await this.runTest('访问首页', () => this.testHomePage());
      await this.runTest('访问文档页面', () => this.testDocumentsPage());
      await this.runTest('访问知识图谱页面', () => this.testKnowledgeGraphPage());
      await this.runTest('检查聊天界面', () => this.testChatInterface());
    } finally {
      await this.teardown();
    }
    
    return this.results;
  }
}

module.exports = AnonymousUserTests;
