const { Builder, By, until } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');
const path = require('path');
const fs = require('fs');

async function captureTestScreenshots() {
  const screenshotDir = path.join(__dirname, 'screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
  }

  const options = new edge.Options();
  options.addArguments('--headless=new');
  options.addArguments('--disable-gpu');
  options.addArguments('--no-sandbox');
  options.windowSize({ width: 1920, height: 1080 });

  const driver = await new Builder()
    .forBrowser('MicrosoftEdge')
    .setEdgeOptions(options)
    .build();

  try {
    console.log('正在截取测试截图...\n');

    console.log('1. 截取首页...');
    await driver.get('http://127.0.0.1:3000');
    await new Promise(r => setTimeout(r, 2000));
    let screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '01-homepage.png'), screenshot, 'base64');
    console.log('✅ 首页截图完成');

    console.log('2. 截取文档页面...');
    await driver.get('http://127.0.0.1:3000/documents');
    await new Promise(r => setTimeout(r, 3000));
    await driver.executeScript('return document.readyState').then(state => {
      console.log('   页面状态:', state);
    });
    await new Promise(r => setTimeout(r, 2000));
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '02-documents.png'), screenshot, 'base64');
    console.log('✅ 文档页面截图完成');

    console.log('3. 截取知识图谱页面...');
    await driver.get('http://127.0.0.1:3000/kg');
    await new Promise(r => setTimeout(r, 3000));
    await driver.executeScript('return document.readyState').then(state => {
      console.log('   页面状态:', state);
    });
    await new Promise(r => setTimeout(r, 2000));
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '03-knowledge-graph.png'), screenshot, 'base64');
    console.log('✅ 知识图谱页面截图完成');

    console.log('4. 截取设置页面...');
    await driver.get('http://127.0.0.1:3000/settings');
    await new Promise(r => setTimeout(r, 3000));
    await driver.executeScript('return document.readyState').then(state => {
      console.log('   页面状态:', state);
    });
    await new Promise(r => setTimeout(r, 2000));
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '04-settings.png'), screenshot, 'base64');
    console.log('✅ 设置页面截图完成');

    console.log('5. 截取登录流程...');
    await driver.get('http://127.0.0.1:3000');
    await new Promise(r => setTimeout(r, 2000));
    
    const accountTrigger = await driver.findElement(By.css('[data-testid="account-trigger"]'));
    await accountTrigger.click();
    await new Promise(r => setTimeout(r, 500));
    
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '05-login-menu.png'), screenshot, 'base64');
    console.log('✅ 登录菜单截图完成');

    const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));
    await loginButton.click();
    await new Promise(r => setTimeout(r, 1000));
    
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '06-login-modal.png'), screenshot, 'base64');
    console.log('✅ 登录模态框截图完成');

    console.log('\n所有截图已保存到:', screenshotDir);
    
  } catch (error) {
    console.error('截图失败:', error.message);
  } finally {
    await driver.quit();
  }
}

captureTestScreenshots().catch(console.error);
