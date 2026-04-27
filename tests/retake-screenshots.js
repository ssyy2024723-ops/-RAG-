const { Builder, By, until } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');
const path = require('path');
const fs = require('fs');

async function retakeScreenshots() {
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
    console.log('正在重新截取文档管理和系统设置页面...\n');

    // 先登录（如果需要）
    console.log('0. 尝试登录...');
    await driver.get('http://127.0.0.1:3000');
    await new Promise(r => setTimeout(r, 2000));
    
    try {
      // 检查是否有登录按钮
      const accountTrigger = await driver.findElement(By.css('[data-testid="account-trigger"]'));
      await accountTrigger.click();
      await new Promise(r => setTimeout(r, 500));
      
      const loginButton = await driver.findElement(By.css('[data-testid="login-button"]'));
      await loginButton.click();
      await new Promise(r => setTimeout(r, 1000));
      
      // 填写登录表单
      const usernameInput = await driver.findElement(By.css('[data-testid="username-input"]'));
      await usernameInput.sendKeys('admin');
      
      const passwordInput = await driver.findElement(By.css('[data-testid="password-input"]'));
      await passwordInput.sendKeys('admin123');
      
      const submitButton = await driver.findElement(By.css('[data-testid="login-submit"]'));
      await submitButton.click();
      await new Promise(r => setTimeout(r, 2000));
      
      console.log('✅ 登录成功');
    } catch (e) {
      console.log('⚠️  跳过登录（可能已登录或不需要）');
    }

    // 截取文档管理页面
    console.log('\n1. 截取文档管理页面...');
    await driver.get('http://127.0.0.1:3000/documents');
    await new Promise(r => setTimeout(r, 3000)); // 等待页面完全加载
    
    // 等待页面关键元素加载
    try {
      await driver.wait(until.elementLocated(By.css('main')), 5000);
    } catch (e) {
      console.log('⚠️  等待页面元素超时，继续截图');
    }
    
    let screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '02-documents.png'), screenshot, 'base64');
    console.log('✅ 文档管理页面截图完成');

    // 截取系统设置页面
    console.log('\n2. 截取系统设置页面...');
    await driver.get('http://127.0.0.1:3000/settings');
    await new Promise(r => setTimeout(r, 3000)); // 等待页面完全加载
    
    // 等待页面关键元素加载
    try {
      await driver.wait(until.elementLocated(By.css('main')), 5000);
    } catch (e) {
      console.log('⚠️  等待页面元素超时，继续截图');
    }
    
    screenshot = await driver.takeScreenshot();
    fs.writeFileSync(path.join(screenshotDir, '04-settings.png'), screenshot, 'base64');
    console.log('✅ 系统设置页面截图完成');

    console.log('\n所有截图已保存到:', screenshotDir);
    console.log('\n请检查以下文件:');
    console.log('- tests/screenshots/02-documents.png');
    console.log('- tests/screenshots/04-settings.png');
    
  } catch (error) {
    console.error('截图失败:', error.message);
    console.error(error.stack);
  } finally {
    await driver.quit();
  }
}

retakeScreenshots().catch(console.error);
