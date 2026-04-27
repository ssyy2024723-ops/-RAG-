const AnonymousUserTests = require('./e2e/anonymous-user-tests');
const { generateReport } = require('./utils/helpers');
const path = require('path');

async function runE2ETests() {
  console.log('========================================');
  console.log('前端 E2E 测试');
  console.log('========================================');
  
  const anonymousTests = new AnonymousUserTests();
  const results = await anonymousTests.runAll();
  
  const reportPath = path.join(__dirname, '..', 'e2e-test-report.md');
  generateReport(results, reportPath);
  
  const passed = results.filter(r => r.status === 'passed').length;
  const failed = results.filter(r => r.status === 'failed').length;
  const total = results.length;
  
  console.log(`\n总计: ${total} 个测试`);
  console.log(`通过: ${passed}`);
  console.log(`失败: ${failed}`);
  console.log(`通过率: ${total > 0 ? ((passed / total) * 100).toFixed(2) : 0}%`);
  
  process.exit(failed > 0 ? 1 : 0);
}

runE2ETests().catch(error => {
  console.error('测试运行器发生错误:', error);
  process.exit(1);
});
