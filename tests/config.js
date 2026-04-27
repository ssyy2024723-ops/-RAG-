// 测试配置文件
module.exports = {
  // 后端配置
  backend: {
    baseUrl: 'http://127.0.0.1:8000',
    apiPrefix: '/api/v1',
    timeout: 30000
  },
  
  // 前端配置
  frontend: {
    baseUrl: 'http://127.0.0.1:3000',
    timeout: 30000
  },
  
  // 管理员凭证
  admin: {
    username: 'admin',
    password: 'admin123'
  },
  
  // 浏览器配置
  browser: {
    headless: true,
    slowMo: 50,
    defaultTimeout: 15000,
    viewport: {
      width: 1920,
      height: 1080
    }
  },
  
  // 测试数据
  testData: {
    sampleDocument: {
      name: 'test-document.txt',
      content: '这是一个测试文档。\n\n它包含一些测试内容用于知识图谱构建。\n\n测试实体包括：张三、李四、王五。\n\n他们在北京工作。'
    },
    chatQuestion: '文档中提到了哪些人？',
    searchKeyword: '张三'
  },
  
  // 测试超时配置
  timeouts: {
    pageLoad: 15000,
    apiCall: 15000,
    documentProcessing: 60000,
    elementWait: 5000
  }
};
