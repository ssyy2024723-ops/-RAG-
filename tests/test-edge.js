const { Builder } = require('selenium-webdriver');
const edge = require('selenium-webdriver/edge');

async function testEdgeSetup() {
  console.log('测试 Edge 浏览器设置...');
  
  let driver;
  try {
    const service = new edge.ServiceBuilder(
      require('edgedriver').path
    );
    
    const options = new edge.Options();
    options.addArguments('--headless=new');
    options.addArguments('--disable-gpu');
    options.addArguments('--no-sandbox');
    options.addArguments('--disable-dev-shm-usage');
    
    console.log('EdgeDriver 路径:', require('edgedriver').path);
    console.log('启动 Edge 浏览器...');
    
    driver = await new Builder()
      .forBrowser('MicrosoftEdge')
      .setEdgeService(service)
      .setEdgeOptions(options)
      .build();
    
    console.log('✅ Edge 浏览器启动成功');
    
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

testEdgeSetup();
