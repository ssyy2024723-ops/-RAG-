const BackendAPITests = require('./api/backend-tests');
const AnonymousUserTests = require('./e2e/anonymous-user-tests');
const AdminUserTests = require('./e2e/admin-user-tests');
const IntegrationTests = require('./integration/integration-tests');
const ErrorScenarioTests = require('./security/error-scenario-tests');
const { generateReport } = require('./utils/helpers');
const path = require('path');

async function runAllTests() {
  console.log('========================================');
  console.log('开始执行完整测试套件');
  console.log('========================================');
  
  const allResults = [];
  
  try {
    console.log('\n[1/5] 后端 API 测试');
    const backendTests = new BackendAPITests();
    const backendResults = await backendTests.runAll();
    allResults.push(...backendResults);
  } catch (error) {
    console.error('后端测试失败:', error.message);
    allResults.push({
      name: '后端 API 测试套件',
      status: 'failed',
      duration: 0,
      error: error.message
    });
  }
  
  try {
    console.log('\n[2/5] 匿名用户前端测试');
    const anonymousTests = new AnonymousUserTests();
    const anonymousResults = await anonymousTests.runAll();
    allResults.push(...anonymousResults);
  } catch (error) {
    console.error('匿名用户测试失败:', error.message);
    allResults.push({
      name: '匿名用户前端测试套件',
      status: 'failed',
      duration: 0,
      error: error.message
    });
  }
  
  try {
    console.log('\n[3/5] 管理员前端测试');
    const adminTests = new AdminUserTests();
    const adminResults = await adminTests.runAll();
    allResults.push(...adminResults);
  } catch (error) {
    console.error('管理员测试失败:', error.message);
    allResults.push({
      name: '管理员前端测试套件',
      status: 'failed',
      duration: 0,
      error: error.message
    });
  }
  
  try {
    console.log('\n[4/5] 端到端集成测试');
    const integrationTests = new IntegrationTests();
    const integrationResults = await integrationTests.runAll();
    allResults.push(...integrationResults);
  } catch (error) {
    console.error('集成测试失败:', error.message);
    allResults.push({
      name: '端到端集成测试套件',
      status: 'failed',
      duration: 0,
      error: error.message
    });
  }
  
  try {
    console.log('\n[5/5] 错误场景和安全测试');
    const errorTests = new ErrorScenarioTests();
    const errorResults = await errorTests.runAll();
    allResults.push(...errorResults);
  } catch (error) {
    console.error('错误场景测试失败:', error.message);
    allResults.push({
      name: '错误场景测试套件',
      status: 'failed',
      duration: 0,
      error: error.message
    });
  }
  
  console.log('\n========================================');
  console.log('测试执行完成');
  console.log('========================================');
  
  const reportPath = path.join(__dirname, '..', 'test-report.md');
  generateReport(allResults, reportPath);
  
  const passed = allResults.filter(r => r.status === 'passed').length;
  const failed = allResults.filter(r => r.status === 'failed').length;
  const total = allResults.length;
  
  console.log(`\n总计: ${total} 个测试`);
  console.log(`通过: ${passed}`);
  console.log(`失败: ${failed}`);
  console.log(`通过率: ${total > 0 ? ((passed / total) * 100).toFixed(2) : 0}%`);
  
  process.exit(failed > 0 ? 1 : 0);
}

runAllTests().catch(error => {
  console.error('测试运行器发生错误:', error);
  process.exit(1);
});
