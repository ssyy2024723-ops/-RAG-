const config = require('../config');

async function cleanupTestDocuments(apiBase, auth) {
  try {
    const response = await fetch(`${apiBase}/documents`);
    if (!response.ok) return;
    
    const data = await response.json();
    const documents = data.items || data;
    
    const testDocs = documents.filter(doc => 
      doc.name && doc.name.startsWith('test-')
    );
    
    for (const doc of testDocs) {
      try {
        await fetch(`${apiBase}/documents/${doc.id}`, {
          method: 'DELETE',
          headers: {
            'Authorization': `Bearer ${auth.accessToken}`
          }
        });
        console.log(`已删除测试文档: ${doc.name}`);
      } catch (error) {
        console.error(`删除文档失败 ${doc.name}:`, error.message);
      }
    }
    
    return testDocs.length;
  } catch (error) {
    console.error('清理测试文档失败:', error.message);
    return 0;
  }
}

async function waitForDocumentReady(apiBase, documentId, maxWaitMs = 60000) {
  const startTime = Date.now();
  const pollInterval = 2000;
  
  while (Date.now() - startTime < maxWaitMs) {
    try {
      const response = await fetch(`${apiBase}/documents/${documentId}`);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const doc = await response.json();
      const status = doc.status || doc.current_status;
      
      if (status === 'ready') {
        return { success: true, document: doc };
      }
      
      if (status === 'failed' || status === 'cancelled') {
        return { 
          success: false, 
          error: `Document processing ${status}`,
          document: doc 
        };
      }
      
      await new Promise(resolve => setTimeout(resolve, pollInterval));
    } catch (error) {
      console.error('检查文档状态失败:', error.message);
      await new Promise(resolve => setTimeout(resolve, pollInterval));
    }
  }
  
  return { success: false, error: 'Timeout waiting for document' };
}

async function uploadTestDocument(apiBase, auth, filepath, options = {}) {
  const fs = require('fs');
  const path = require('path');
  const FormData = require('form-data');
  
  if (!fs.existsSync(filepath)) {
    throw new Error(`File not found: ${filepath}`);
  }
  
  const form = new FormData();
  form.append('file', fs.createReadStream(filepath));
  
  if (options.indexingType) {
    form.append('indexing_type', options.indexingType);
  }
  
  try {
    const response = await fetch(`${apiBase}/documents/upload`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${auth.accessToken}`,
        ...form.getHeaders()
      },
      body: form
    });
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || `Upload failed: ${response.status}`);
    }
    
    const result = await response.json();
    console.log(`文档上传成功: ${path.basename(filepath)}`);
    return result;
  } catch (error) {
    console.error('文档上传失败:', error.message);
    throw error;
  }
}

async function processDocument(apiBase, auth, documentId, indexingType = 'rag') {
  try {
    const response = await fetch(
      `${apiBase}/documents/${documentId}/process?indexing_type=${indexingType}`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${auth.accessToken}`,
          'Content-Type': 'application/json'
        }
      }
    );
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail?.message || `Process failed: ${response.status}`);
    }
    
    const result = await response.json();
    console.log(`文档处理已启动: ${documentId}`);
    return result;
  } catch (error) {
    console.error('文档处理失败:', error.message);
    throw error;
  }
}

async function checkServerHealth(baseUrl, maxRetries = 3) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      const response = await fetch(`${baseUrl}/`, { timeout: 5000 });
      if (response.ok) {
        return true;
      }
    } catch (error) {
      if (i === maxRetries - 1) {
        console.error(`服务器健康检查失败 (${maxRetries} 次重试):`, error.message);
        return false;
      }
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
  }
  return false;
}

module.exports = {
  cleanupTestDocuments,
  waitForDocumentReady,
  uploadTestDocument,
  processDocument,
  checkServerHealth
};
