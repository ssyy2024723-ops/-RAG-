const { Builder } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

async function testBrowserSetup() {
  console.log('测试浏览器设置...');
  
  let driver;
  try {
    const service = new chrome.ServiceBuilder(
      require('chromedriver').path
    );
    
    const options = new chrome.Options();
    options.addArguments('--headless=new');
    options.addArguments('--disable-gpu');
    options.addArguments('--no-sandbox');
    options.addArguments('--disable-dev-shm-usage');
    
    console.log('ChromeDriver 路径:', require('chromedriver').path);
    console.log('启动浏览器...');
    
    driver = await new Builder()
      .forBrowser('chrome')
      .setChromeService(service)
      .setChromeOptions(options)
      .build();
    
    console.log('✅ 浏览器启动成功');
    
    console.log('访问测试页面...');
    await driver.get('http://127.0.0.1:3000');
    
    const title = await driver.getTitle();
    console.log('✅ 页面标题:', title);
    
    await driver.quit();
    console.log('✅ 测试完成');
    
  } catch (error) {
    console.error('❌ 测试失败:', error.message);
    if (driver) {
      await driver.quit();
    }
    process.exit(1);
  }
}

testBrowserSetup();
