const BackendAPITests = require('./api/backend-tests');

async function runQuickTests() {
  console.log('========================================');
  console.log('快速 API 测试');
  console.log('========================================');
  
  const backendTests = new BackendAPITests();
  const results = await backendTests.runAll();
  
  const passed = results.filter(r => r.status === 'passed').length;
  const failed = results.filter(r => r.status === 'failed').length;
  const total = results.length;
  
  console.log(`\n总计: ${total} 个测试`);
  console.log(`通过: ${passed}`);
  console.log(`失败: ${failed}`);
  console.log(`通过率: ${total > 0 ? ((passed / total) * 100).toFixed(2) : 0}%`);
  
  process.exit(failed > 0 ? 1 : 0);
}

runQuickTests().catch(error => {
  console.error('测试运行器发生错误:', error);
  process.exit(1);
});
