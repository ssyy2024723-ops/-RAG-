<template>
  <div class="app">
    <AuthGate 
      :is-open="authModalOpen" 
      @login="handleLogin" 
      @close="handleCloseAuthModal" 
      ref="authGateRef"
    />
    
    <div class="app-shell">
      <Sidebar 
        :active-section="activeSection"
        :active-session-id="activeSessionId"
        :sessions="sessions"
        :auth="auth"
        :auth-checking="authChecking"
        @set-section="setActiveSection"
        @new-session="handleNewSession"
        @set-session="handleSetSession"
        @open-auth="handleOpenAuthModal"
        @logout="handleLogout"
      />
      
      <main class="main-panel">
        <header class="topbar topbar-minimal">
          <h2 id="page-title">{{ pageTitle }}</h2>
        </header>
        
        <Workspace 
          v-if="activeSection === 'workspace'"
          :active-session="activeSession"
          :documents="documents"
          :documents-loaded="documentsLoaded"
          :documents-error="documentsError"
          :graph-panel-open="graphPanelOpen"
          :graph-data="graphData"
          :graph-active-node="graphActiveNode"
          @toggle-graph="toggleGraphPanel"
          @load-graph="loadGraph"
          @export-graph="exportGraph"
          @search-graph="searchGraph"
          @center-graph="centerGraphOnFocus"
          @fit-graph="fitGraphToViewport"
          @pin-graph-node="pinActiveGraphNode"
          @reset-graph="resetGraphViewState"
          @apply-graph-filters="applyGraphFilters"
          @open-doc-picker="openDocPicker"
          @refresh-documents="loadDocuments"
          @submit-chat="submitChat"
          @clear-chat="clearChat"
          @preview-citation="previewCitation"
        />
        
        <Documents 
          v-else-if="activeSection === 'documents'"
          :documents="documents"
          :documents-loaded="documentsLoaded"
          :documents-error="documentsError"
          @upload-files="uploadFiles"
          @load-documents="loadDocuments"
          @delete-document="deleteDocument"
        />
        
        <Settings 
          v-else-if="activeSection === 'settings'"
          :settings="settings"
          @save-settings="saveSettings"
          @load-remote-settings="loadRemoteSettings"
          @sync-settings-to-remote="syncSettingsToRemote"
          @ping-api="pingApi"
          @open-settings-modal="openSettingsModal"
        />
      </main>
    </div>
    
    <!-- 文档选择器模态框 -->
    <div id="doc-picker-modal" class="modal-overlay" :class="{ 'hidden': !docPickerOpen }">
      <div class="modal-panel">
        <div class="modal-head">
          <div>
            <p class="eyebrow">Knowledge Document Picker</p>
            <h3>选择当前会话文档</h3>
          </div>
          <div class="inline-actions">
            <button id="toggle-doc-selection-btn" class="button button-secondary subtle-btn" @click="toggleAllDocs">全选 / 反选</button>
            <button id="close-doc-picker-btn" class="button button-secondary subtle-btn" @click="closeDocPicker">关闭</button>
          </div>
        </div>

        <div class="modal-toolbar">
          <label class="field no-margin modal-filter">
            <span>状态筛选</span>
            <select id="doc-picker-status-filter" v-model="docPickerStatus" @change="renderDocPickerList">
              <option value="all">全部状态</option>
              <option value="ready">ready</option>
              <option value="uploaded">uploaded</option>
              <option value="queued">queued</option>
              <option value="processing">processing</option>
              <option value="failed">failed</option>
            </select>
          </label>
          <label class="field no-margin modal-search">
            <span>搜索文档</span>
            <input id="doc-picker-search" type="text" v-model="docPickerSearch" @input="renderDocPickerList" placeholder="按文档名、类型或集合筛选" />
          </label>
        </div>

        <div class="modal-body">
          <div id="doc-picker-list" class="doc-picker-list">
            <div v-if="documentsError" class="empty-state">
              文档库读取失败：{{ documentsError }}
            </div>
            <div v-else-if="!documentsLoaded" class="empty-state">
              正在读取真实文档列表...
            </div>
            <div v-else-if="!documents.length" class="empty-state">
              当前集合还没有文档。
            </div>
            <div v-else-if="!filteredPickerDocs.length" class="empty-state">
              没有符合当前筛选条件的文档。
            </div>
            <div v-else v-for="doc in filteredPickerDocs" :key="doc.id" class="picker-doc-item" :class="{ active: selectedDocIds.has(doc.id), disabled: !isReadyStatus(doc.status) }" :data-doc-id="doc.id" :data-selectable="isReadyStatus(doc.status)">
              <div class="picker-doc-head">
                <label class="knowledge-doc-title">
                  <input type="checkbox" :checked="selectedDocIds.has(doc.id)" :disabled="!isReadyStatus(doc.status)" @change="toggleDocSelection(doc.id)" />
                  <strong>{{ doc.name }}</strong>
                </label>
                <span class="doc-status" :class="statusTone(doc.status)">{{ statusDisplayLabel(doc) }}</span>
              </div>
              <div class="knowledge-doc-meta">
                {{ doc.fileType.toUpperCase() }} · {{ doc.currentIndexingType ? `索引: ${modeLabel(doc.currentIndexingType)}` : '尚未生成索引' }}
              </div>
              <div class="doc-note">
                {{ isReadyStatus(doc.status) ? '可参与当前问答' : (doc.failureReason || doc.detail || '仅 ready 状态文档可加入问答') }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 引用详情模态框 -->
    <div id="citation-modal" class="modal-overlay" :class="{ 'hidden': !citationModalOpen }">
      <div class="modal-panel citation-modal-panel">
        <div class="modal-head">
          <div>
            <p class="eyebrow">Citation Detail</p>
            <h3 id="citation-modal-title">{{ citationModalTitle }}</h3>
          </div>
          <div class="inline-actions">
            <button id="citation-modal-close-btn" class="button button-secondary subtle-btn" @click="closeCitationModal">关闭</button>
          </div>
        </div>

        <div class="modal-body citation-modal-body">
          <div class="citation-modal-stack">
            <div id="citation-modal-meta" class="result-box" :class="{ 'empty-state': !currentCitation }">
              {{ currentCitation ? `文档：${currentCitation.document}\n片段索引：${currentCitation.index}` : '点击聊天中的引用后在这里查看来源信息。' }}
            </div>
            <div class="sub-panel">
              <h4>引用片段</h4>
              <div id="citation-modal-snippet" class="result-box" :class="{ 'empty-state': !currentCitation }">
                {{ currentCitation ? currentCitation.snippet : '这里会显示引用返回的片段内容。' }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 设置编辑模态框 -->
    <div id="settings-modal" class="modal-overlay" :class="{ 'hidden': !settingsModalOpen }">
      <div class="modal-panel settings-modal-panel">
        <div class="modal-head">
          <div>
            <p class="eyebrow">Settings Editor</p>
            <h3 id="settings-modal-title">{{ settingsModalTitle }}</h3>
          </div>
          <div class="inline-actions">
            <button id="settings-modal-save-btn" class="button button-primary subtle-btn" @click="saveSettingsModal">保存</button>
            <button id="settings-modal-close-btn" class="button button-secondary subtle-btn" @click="closeSettingsModal">关闭</button>
          </div>
        </div>

        <div class="modal-body settings-modal-body">
          <div id="settings-modal-fields" class="form-grid single-col">
            <label v-for="field in settingsModalFields" :key="field.key" class="field">
              <span>{{ field.label }}</span>
              <input 
                :type="field.type" 
                v-model="settingsModalValues[field.key]" 
                :placeholder="field.placeholder" 
              />
            </label>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue';
import AuthGate from './components/AuthGate.vue';
import Sidebar from './components/Sidebar.vue';
import Workspace from './components/Workspace.vue';
import Documents from './components/Documents.vue';
import Settings from './components/Settings.vue';

// 默认配置
const defaults = {
  apiBase: "http://localhost:8000/api/v1",
  llmModel: "deepseek",
  llmApiBase: "https://api.example.com/v1",
  embeddingModel: "BAAI/bge-m3",
  embeddingApiBase: "",
  rerankModel: "Qwen/Qwen3-Reranker-8B",
  rerankApiBase: "",
  retrievalDocumentCount: 10,
  topKChunks: 5,
  rerankTopN: 20,
  useRerank: true,
  includeSources: true,
  parser: "docling",
  retrievalMode: "hybrid",
  lightragQueryMode: "hybrid",
  chunkSize: 1200,
  chunkOverlap: 120,
  chunkUnit: "characters",
  embeddingDimension: "auto",
  processingTimeoutSeconds: 600,
  lightragLlmMaxAsync: 8,
  lightragEmbeddingBatchNum: 64,
  embeddingBatchSize: 64,
  graphNodeLimit: 12,
  graphFocusDepth: 1
};

// 状态管理
const activeSection = ref('workspace');
const sessions = ref([]);
const activeSessionId = ref('');
const auth = ref({ accessToken: '', expiresAt: '', user: null });
const authChecking = ref(false);
const authModalOpen = ref(false);
const documents = ref([]);
const documentsLoaded = ref(false);
const documentsError = ref('');
const graphPanelOpen = ref(false);
const graphData = ref(null);
const graphActiveNode = ref(null);
const docPickerOpen = ref(false);
const docPickerStatus = ref('all');
const docPickerSearch = ref('');
const citationModalOpen = ref(false);
const currentCitation = ref(null);
const settingsModalOpen = ref(false);
const settingsModalTitle = ref('编辑设置');
const settingsModalFields = ref([]);
const settingsModalValues = ref({});

// 引用
const authGateRef = ref(null);

// 计算属性
const pageTitle = computed(() => {
  const titles = {
    workspace: '工作台',
    documents: '文档中心',
    settings: '模型设置'
  };
  return titles[activeSection.value] || '工作台';
});

const activeSession = computed(() => {
  return sessions.value.find(session => session.id === activeSessionId.value) || sessions.value[0] || { id: '', title: '', messages: [], selectedDocIds: [] };
});

const selectedDocIds = computed(() => {
  return new Set(activeSession.value.selectedDocIds || []);
});

const filteredPickerDocs = computed(() => {
  const keyword = docPickerSearch.value.trim().toLowerCase();
  return documents.value.filter(doc => {
    if (docPickerStatus.value !== 'all' && doc.status !== docPickerStatus.value) return false;
    if (!keyword) return true;
    return `${doc.name} ${doc.fileType} ${doc.currentIndexingType}`.toLowerCase().includes(keyword);
  });
});

// 配置管理
const settings = ref({ ...defaults });

// 初始化
onMounted(() => {
  loadSettings();
  loadSessions();
  ensureSession();
  bootstrapAuthSession();
  loadDocuments();
});

// 会话管理
function loadSessions() {
  try {
    const raw = JSON.parse(localStorage.getItem('ekg-sessions') || '[]');
    if (Array.isArray(raw)) {
      sessions.value = raw.map(normalizeSession).filter(Boolean);
    }
  } catch (error) {
    sessions.value = [];
  }
}

function normalizeSession(raw, index) {
  if (!raw || typeof raw !== 'object') return null;
  return {
    id: raw.id || `session-${Date.now()}-${index}`,
    title: raw.title || `新会话 ${index + 1}`,
    messages: Array.isArray(raw.messages) ? raw.messages : [],
    selectedDocIds: Array.isArray(raw.selectedDocIds) ? raw.selectedDocIds : [],
    citations: Array.isArray(raw.citations) ? raw.citations : []
  };
}

function persistSessions() {
  localStorage.setItem('ekg-sessions', JSON.stringify(sessions.value));
}

function ensureSession() {
  if (!sessions.value.length) {
    sessions.value.push(createSession('新会话 1'));
  }
  activeSessionId.value = sessions.value[0].id;
  persistSessions();
}

function createSession(title) {
  return {
    id: `session-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    title,
    messages: [],
    selectedDocIds: [],
    citations: []
  };
}

function handleNewSession() {
  const session = createSession(`新会话 ${sessions.value.length + 1}`);
  sessions.value.unshift(session);
  activeSessionId.value = session.id;
  persistSessions();
}

function handleSetSession(sessionId) {
  activeSessionId.value = sessionId;
}

// 认证管理
function loadAuth() {
  try {
    const raw = JSON.parse(sessionStorage.getItem('ekg-auth') || '{}');
    return {
      accessToken: raw.accessToken || '',
      expiresAt: raw.expiresAt || '',
      user: raw.user || null
    };
  } catch (error) {
    return { accessToken: '', expiresAt: '', user: null };
  }
}

function persistAuth() {
  if (!auth.value.accessToken || !auth.value.user) {
    sessionStorage.removeItem('ekg-auth');
    return;
  }
  sessionStorage.setItem('ekg-auth', JSON.stringify(auth.value));
}

function clearAuth(options = {}) {
  authChecking.value = false;
  auth.value = { accessToken: '', expiresAt: '', user: null };
  persistAuth();
  if (options.message) {
    setAuthMessage(options.message, options.tone);
  }
}

function setAuthMessage(message, tone) {
  if (authGateRef.value) {
    authGateRef.value.setFeedback(message, tone);
  }
}

async function bootstrapAuthSession() {
  auth.value = loadAuth();
  if (!auth.value.accessToken) {
    authChecking.value = false;
    return;
  }
  authChecking.value = true;
  setAuthMessage('正在检查已保存的登录状态...', '');
  try {
    const response = await fetch(`${settings.value.apiBase}/auth/me`, {
      headers: {
        Authorization: `Bearer ${auth.value.accessToken}`
      }
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || '认证失败');
    }
    auth.value.user = data.user || auth.value.user;
    persistAuth();
    authChecking.value = false;
    setAuthMessage('已恢复登录状态。', 'success');
  } catch (error) {
    clearAuth({ message: `恢复登录状态失败：${error.message}`, tone: 'warning' });
  }
}

async function handleLogin(credentials) {
  const { username, password } = credentials;
  authChecking.value = true;
  setAuthMessage('正在登录...', '');
  try {
    const response = await fetch(`${settings.value.apiBase}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || '登录失败');
    auth.value = {
      accessToken: data.access_token,
      expiresAt: data.expires_at,
      user: data.user || null
    };
    persistAuth();
    authChecking.value = false;
    setAuthMessage(`登录成功：${auth.value.user?.username || username}`, 'success');
    handleCloseAuthModal();
    await loadDocuments();
  } catch (error) {
    clearAuth({ message: `登录失败：${error.message}`, tone: 'error' });
  }
}

async function handleLogout() {
  if (!auth.value.accessToken) {
    clearAuth({ message: '当前没有活动登录。', tone: '' });
    return;
  }
  try {
    await fetch(`${settings.value.apiBase}/auth/logout`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${auth.value.accessToken}` }
    });
  } catch (error) {}
  clearAuth({ message: '已退出登录。', tone: 'success' });
}

function handleOpenAuthModal() {
  authModalOpen.value = true;
}

function handleCloseAuthModal() {
  authModalOpen.value = false;
}

// 文档管理
async function loadDocuments(options = {}) {
  documentsLoaded.value = false;
  documentsError.value = '';
  try {
    // 这里应该调用真实的API
    // const response = await fetch(`${settings.value.apiBase}/documents`);
    // const data = await response.json();
    // documents.value = data;
    
    // 模拟数据
    documents.value = [
      {
        id: '1',
        name: '测试文档1',
        status: 'ready',
        fileType: 'pdf',
        currentIndexingType: 'rag'
      },
      {
        id: '2',
        name: '测试文档2',
        status: 'processing',
        fileType: 'docx',
        currentIndexingType: 'lightrag'
      }
    ];
    documentsLoaded.value = true;
    if (!options.silent) {
      // 显示成功消息
    }
  } catch (error) {
    documentsError.value = error.message;
  }
}

async function uploadFiles({ mode, files }) {
  try {
    // 这里应该调用真实的API
    console.log(`上传 ${files.length} 个文件到 ${mode}`);
    // 模拟上传成功
    await new Promise(resolve => setTimeout(resolve, 1000));
    await loadDocuments();
  } catch (error) {
    console.error('上传失败:', error);
  }
}

async function deleteDocument(docId) {
  try {
    // 这里应该调用真实的API
    console.log(`删除文档 ${docId}`);
    // 模拟删除成功
    await new Promise(resolve => setTimeout(resolve, 500));
    await loadDocuments();
  } catch (error) {
    console.error('删除失败:', error);
  }
}

// 文档选择器
function openDocPicker() {
  docPickerOpen.value = true;
  if (!documentsLoaded.value) {
    loadDocuments({ silent: true });
  }
}

function closeDocPicker() {
  docPickerOpen.value = false;
  docPickerSearch.value = '';
  docPickerStatus.value = 'all';
}

function toggleAllDocs() {
  const readyDocs = filteredPickerDocs.value.filter(doc => isReadyStatus(doc.status));
  const allSelected = readyDocs.every(doc => selectedDocIds.value.has(doc.id));
  const newSelected = allSelected ? [] : readyDocs.map(doc => doc.id);
  
  const session = activeSession.value;
  session.selectedDocIds = newSelected;
  persistSessions();
}

function toggleDocSelection(docId) {
  const session = activeSession.value;
  const currentSelected = new Set(session.selectedDocIds || []);
  if (currentSelected.has(docId)) {
    currentSelected.delete(docId);
  } else {
    currentSelected.add(docId);
  }
  session.selectedDocIds = Array.from(currentSelected);
  persistSessions();
}

function renderDocPickerList() {
  // 由于使用了计算属性，这里不需要手动渲染
}

// 聊天管理
function submitChat(question) {
  const session = activeSession.value;
  session.messages.push({
    role: 'user',
    text: question
  });
  
  // 模拟助手回复
  setTimeout(() => {
    session.messages.push({
      role: 'assistant',
      text: `这是对问题 "${question}" 的回复。`
    });
    persistSessions();
  }, 1000);
  
  persistSessions();
}

function clearChat() {
  const session = activeSession.value;
  session.messages = [];
  persistSessions();
}

// 引用管理
function previewCitation(citationId) {
  const session = activeSession.value;
  const citation = session.citations.find(item => item.id === citationId);
  if (citation) {
    currentCitation.value = citation;
    citationModalOpen.value = true;
  }
}

function closeCitationModal() {
  citationModalOpen.value = false;
  currentCitation.value = null;
}

// 图谱管理
function toggleGraphPanel() {
  graphPanelOpen.value = !graphPanelOpen.value;
}

function loadGraph() {
  // 模拟加载图谱数据
  graphData.value = {
    nodes: [
      { id: '1', name: '实体1', type: 'person' },
      { id: '2', name: '实体2', type: 'organization' },
      { id: '3', name: '实体3', type: 'concept' }
    ],
    edges: [
      { source: '1', target: '2', label: '关联' },
      { source: '2', target: '3', label: '包含' }
    ]
  };
}

function exportGraph() {
  if (graphData.value) {
    const dataStr = JSON.stringify(graphData.value, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'graph.json';
    link.click();
    URL.revokeObjectURL(url);
  }
}

function searchGraph(query) {
  console.log('搜索图谱:', query);
}

function centerGraphOnFocus() {
  console.log('回到焦点');
}

function fitGraphToViewport() {
  console.log('适配画布');
}

function pinActiveGraphNode() {
  console.log('锁定当前节点');
}

function resetGraphViewState() {
  console.log('重置视图');
}

function applyGraphFilters(filters) {
  console.log('应用图谱过滤器:', filters);
}

// 设置管理
function loadSettings() {
  try {
    const raw = JSON.parse(localStorage.getItem('ekg-settings') || '{}');
    settings.value = { ...defaults, ...raw };
  } catch (error) {
    settings.value = { ...defaults };
  }
}

function saveSettings(newSettings) {
  settings.value = { ...settings.value, ...newSettings };
  localStorage.setItem('ekg-settings', JSON.stringify(settings.value));
  // 显示保存成功消息
}

async function loadRemoteSettings() {
  try {
    // 这里应该调用真实的API
    console.log('从后端读取设置');
  } catch (error) {
    console.error('读取远端设置失败:', error);
  }
}

async function syncSettingsToRemote(newSettings) {
  try {
    // 这里应该调用真实的API
    console.log('同步设置到后端:', newSettings);
  } catch (error) {
    console.error('同步设置失败:', error);
  }
}

async function pingApi() {
  try {
    const response = await fetch(`${settings.value.apiBase}/health`);
    if (response.ok) {
      console.log('API 连接成功');
    } else {
      console.error('API 连接失败');
    }
  } catch (error) {
    console.error('API 连接错误:', error);
  }
}

function openSettingsModal(setting) {
  const settingsPanels = {
    backend: {
      title: '编辑 Backend API',
      fields: [
        { key: 'apiBase', label: 'API Base URL', type: 'url', placeholder: defaults.apiBase }
      ]
    },
    llm: {
      title: '编辑 LLM 设置',
      fields: [
        { key: 'llmModel', label: '模型名称', type: 'text', placeholder: defaults.llmModel },
        { key: 'llmApiBase', label: '接口地址', type: 'url', placeholder: defaults.llmApiBase }
      ]
    },
    embedding: {
      title: '编辑 Embedding 设置',
      fields: [
        { key: 'embeddingModel', label: '模型名称', type: 'text', placeholder: defaults.embeddingModel },
        { key: 'embeddingApiBase', label: '接口地址', type: 'url', placeholder: 'https://api.example.com/v1' }
      ]
    },
    rerank: {
      title: '编辑 Rerank 设置',
      fields: [
        { key: 'rerankModel', label: '模型名称', type: 'text', placeholder: defaults.rerankModel },
        { key: 'rerankApiBase', label: '接口地址', type: 'url', placeholder: 'https://api.example.com/v1' }
      ]
    }
  };
  
  const panel = settingsPanels[setting];
  if (panel) {
    settingsModalTitle.value = panel.title;
    settingsModalFields.value = panel.fields;
    settingsModalValues.value = {};
    panel.fields.forEach(field => {
      settingsModalValues.value[field.key] = settings.value[field.key];
    });
    settingsModalOpen.value = true;
  }
}

function saveSettingsModal() {
  saveSettings(settingsModalValues.value);
  closeSettingsModal();
}

function closeSettingsModal() {
  settingsModalOpen.value = false;
}

// 辅助函数
function isReadyStatus(status) {
  return status === 'ready';
}

function statusTone(status) {
  const tones = {
    ready: 'success',
    processing: 'info',
    uploaded: 'neutral',
    failed: 'error'
  };
  return tones[status] || 'neutral';
}

function statusDisplayLabel(doc) {
  const labels = {
    ready: '就绪',
    processing: '处理中',
    uploaded: '已上传',
    failed: '失败'
  };
  return labels[doc.status] || doc.status;
}

function modeLabel(mode) {
  const labels = {
    rag: 'RAG',
    lightrag: 'LightRAG'
  };
  return labels[mode] || mode;
}

function setActiveSection(section) {
  activeSection.value = section;
}
</script>

<style>
/* 导入原始样式 */
@import './style.css';
</style>