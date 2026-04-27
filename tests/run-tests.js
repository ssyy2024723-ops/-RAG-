const BackendAPITests = require('./api/backend-tests');
const { generateReport } = require('./utils/helpers');
const path = require('path');

async function runCompleteTests() {
  console.log('========================================');
  console.log('完整测试套件（API + 说明）');
  console.log('========================================');
  
  const allResults = [];
  
  console.log('\n[1/2] 后端 API 测试');
  const backendTests = new BackendAPITests();
  const backendResults = await backendTests.runAll();
  allResults.push(...backendResults);
  
  console.log('\n[2/2] 前端 E2E 测试');
  console.log('⚠️  跳过：需要安装 Google Chrome 浏览器');
  console.log('说明：前端 E2E 测试需要 Chrome 浏览器支持');
  console.log('安装 Chrome 后可运行: node tests/run-e2e-tests.js');
  
  allResults.push({
    name: '前端匿名用户测试（需要 Chrome）',
    status: 'skipped',
    duration: 0,
    details: '需要安装 Google Chrome 浏览器'
  });
  
  allResults.push({
    name: '前端管理员测试（需要 Chrome）',
    status: 'skipped',
    duration: 0,
    details: '需要安装 Google Chrome 浏览器'
  });
  
  allResults.push({
    name: '端到端集成测试（需要 Chrome）',
    status: 'skipped',
    duration: 0,
    details: '需要安装 Google Chrome 浏览器'
  });
  
  console.log('\n========================================');
  console.log('测试执行完成');
  console.log('========================================');
  
  const reportPath = path.join(__dirname, '..', 'test-report.md');
  generateReport(allResults, reportPath);
  
  const passed = allResults.filter(r => r.status === 'passed').length;
  const failed = allResults.filter(r => r.status === 'failed').length;
  const skipped = allResults.filter(r => r.status === 'skipped').length;
  const total = allResults.length;
  
  console.log(`\n总计: ${total} 个测试`);
  console.log(`通过: ${passed}`);
  console.log(`失败: ${failed}`);
  console.log(`跳过: ${skipped}`);
  console.log(`通过率: ${total - skipped > 0 ? ((passed / (total - skipped)) * 100).toFixed(2) : 0}%`);
  
  process.exit(failed > 0 ? 1 : 0);
}

runCompleteTests().catch(error => {
  console.error('测试运行器发生错误:', error);
  process.exit(1);
});
