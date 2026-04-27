const fs = require('fs');
const path = require('path');

/**
 * 等待指定时间
 */
async function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * 生成测试报告
 */
function generateReport(results, outputPath) {
  const timestamp = new Date().toISOString();
  const totalTests = results.length;
  const passedTests = results.filter(r => r.status === 'passed').length;
  const failedTests = results.filter(r => r.status === 'failed').length;
  const skippedTests = results.filter(r => r.status === 'skipped').length;
  
  let report = `# 测试报告\n\n`;
  report += `生成时间: ${timestamp}\n\n`;
  report += `## 测试统计\n\n`;
  report += `- 总测试数: ${totalTests}\n`;
  report += `- 通过: ${passedTests}\n`;
  report += `- 失败: ${failedTests}\n`;
  report += `- 跳过: ${skippedTests}\n`;
  report += `- 通过率: ${totalTests > 0 ? ((passedTests / totalTests) * 100).toFixed(2) : 0}%\n\n`;
  
  report += `## 测试详情\n\n`;
  
  results.forEach((result, index) => {
    const icon = result.status === 'passed' ? '✅' : result.status === 'failed' ? '❌' : '⏭️';
    report += `### ${icon} ${index + 1}. ${result.name}\n\n`;
    report += `- 状态: ${result.status}\n`;
    report += `- 耗时: ${result.duration}ms\n`;
    
    if (result.error) {
      report += `- 错误信息:\n\`\`\`\n${result.error}\n\`\`\`\n`;
    }
    
    if (result.details) {
      report += `- 详情: ${result.details}\n`;
    }
    
    report += `\n`;
  });
  
  fs.writeFileSync(outputPath, report, 'utf8');
  console.log(`\n测试报告已生成: ${outputPath}`);
}

/**
 * 创建临时测试文件
 */
function createTestFile(filename, content) {
  const tempDir = path.join(__dirname, '..', 'temp');
  if (!fs.existsSync(tempDir)) {
    fs.mkdirSync(tempDir, { recursive: true });
  }
  
  const filePath = path.join(tempDir, filename);
  fs.writeFileSync(filePath, content, 'utf8');
  return filePath;
}

/**
 * 清理临时文件
 */
function cleanupTempFiles() {
  const tempDir = path.join(__dirname, '..', 'temp');
  if (fs.existsSync(tempDir)) {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
}

/**
 * 截图保存
 */
async function takeScreenshot(driver, name) {
  const screenshotDir = path.join(__dirname, '..', 'screenshots');
  if (!fs.existsSync(screenshotDir)) {
    fs.mkdirSync(screenshotDir, { recursive: true });
  }
  
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  const filename = `${name}-${timestamp}.png`;
  const filepath = path.join(screenshotDir, filename);
  
  const screenshot = await driver.takeScreenshot();
  fs.writeFileSync(filepath, screenshot, 'base64');
  console.log(`截图已保存: ${filepath}`);
  return filepath;
}

/**
 * 格式化错误信息
 */
function formatError(error) {
  if (error.response) {
    return `HTTP ${error.response.status}: ${JSON.stringify(error.response.data)}`;
  }
  return error.message || String(error);
}

module.exports = {
  sleep,
  generateReport,
  createTestFile,
  cleanupTempFiles,
  takeScreenshot,
  formatError
};
