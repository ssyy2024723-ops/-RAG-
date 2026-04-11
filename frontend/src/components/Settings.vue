<template>
  <section class="section-grid" id="section-settings">
    <div class="section-shell">
      <div class="grid two-col">
        <article class="panel-card">
          <div class="panel-head">
            <div>
              <p class="panel-kicker">Configuration</p>
              <h3>本地设置总览</h3>
            </div>
            <button id="save-settings-btn" class="button button-primary" @click="saveSettings">保存配置</button>
          </div>

          <div hidden>
            <input id="setting-api-base" type="text" v-model="settings.apiBase" />
            <input id="setting-llm-model" type="text" v-model="settings.llmModel" />
            <input id="setting-embedding-model" type="text" v-model="settings.embeddingModel" />
            <input id="setting-rerank-model" type="text" v-model="settings.rerankModel" />
          </div>

          <div class="settings-category-nav" role="tablist" aria-label="设置分类导航">
            <button 
              v-for="category in settingsCategories" 
              :key="category.key"
              class="settings-category-tab" 
              :class="{ active: activeCategory === category.key }"
              type="button" 
              role="tab"
              :aria-selected="activeCategory === category.key"
              :data-settings-category-tab="category.key"
              @click="setActiveCategory(category.key)"
            >
              {{ category.label }}
            </button>
          </div>

          <div class="settings-stack settings-category-panels">
            <section class="settings-group-block settings-category-panel" :class="{ active: activeCategory === 'resources' }" :data-settings-category-panel="'resources'" :hidden="activeCategory !== 'resources'">
              <div class="settings-group-head">
                <div>
                  <h4>资源设置</h4>
                  <p class="setting-sub">模型与解析器决定新问答和新处理任务的基础能力。</p>
                </div>
                <span class="settings-impact-chip">立即生效 / 新任务</span>
              </div>

              <div class="setting-card connection-setting-card">
                <div class="connection-setting-copy">
                  <span class="setting-label">Backend API</span>
                  <strong id="backend-api-display">{{ settings.apiBase }}</strong>
                  <div class="setting-sub api-status-inline">
                    <span class="status-badge inline-status-badge">API</span>
                    <span id="api-status-text">{{ apiStatusText }}</span>
                  </div>
                </div>
                <div class="connection-setting-actions">
                  <button id="ping-api-btn" class="button button-secondary subtle-btn" @click="pingApi">检测连接</button>
                  <button class="button button-secondary subtle-btn setting-open-btn" data-setting="backend" @click="openSettingsModal('backend')">编辑</button>
                </div>
              </div>

              <div class="setting-card">
                <div>
                  <span class="setting-label">LLM 模型</span>
                  <strong id="llm-model-display">{{ settings.llmModel }}</strong>
                  <div class="setting-sub" id="llm-api-display">默认由后端代理调用，不在浏览器持久化 Key</div>
                </div>
                <button class="button button-secondary subtle-btn setting-open-btn" data-setting="llm" @click="openSettingsModal('llm')">编辑</button>
              </div>

              <div class="setting-card">
                <div>
                  <span class="setting-label">Embedding 模型</span>
                  <strong id="embedding-model-display">{{ settings.embeddingModel }}</strong>
                  <div class="setting-sub" id="embedding-api-display">服务端 Embedding Provider</div>
                </div>
                <button class="button button-secondary subtle-btn setting-open-btn" data-setting="embedding" @click="openSettingsModal('embedding')">编辑</button>
              </div>

              <div class="setting-card">
                <div>
                  <span class="setting-label">Rerank 模型</span>
                  <strong id="rerank-model-display">{{ settings.rerankModel }}</strong>
                  <div class="setting-sub" id="rerank-api-display">服务端 Rerank Provider</div>
                </div>
                <button class="button button-secondary subtle-btn setting-open-btn" data-setting="rerank" @click="openSettingsModal('rerank')">编辑</button>
              </div>

              <div class="setting-card static-card">
                <div class="form-grid single-col two-col-grid">
                  <label class="field">
                    <span>解析器</span>
                    <select id="setting-parser" v-model="settings.parser">
                      <option value="docling">Docling</option>
                      <option value="azure-di">Azure Document Intelligence</option>
                      <option value="adobe-pdf">Adobe PDF Extract</option>
                      <option value="basic">Basic Loader</option>
                    </select>
                  </label>
                </div>
              </div>
            </section>

            <section class="settings-group-block settings-category-panel" :class="{ active: activeCategory === 'retrieval' }" :data-settings-category-panel="'retrieval'" :hidden="activeCategory !== 'retrieval'">
              <div class="settings-group-head">
                <div>
                  <h4>检索设置</h4>
                  <p class="setting-sub">这组参数会立即影响新问答，不需要重处理已有文档。</p>
                </div>
                <span class="settings-impact-chip live-chip">立即生效</span>
              </div>

              <div class="setting-card static-card">
                <div class="form-grid single-col two-col-grid">
                  <label class="field">
                    <span>找回文档数量</span>
                    <input id="setting-retrieval-document-count" type="number" min="1" max="100" v-model.number="settings.retrievalDocumentCount" />
                  </label>
                  <label class="field">
                    <span>返回片段数量</span>
                    <input id="setting-top-k-chunks" type="number" min="1" max="20" v-model.number="settings.topKChunks" />
                  </label>
                  <label class="field">
                    <span>重排候选数量</span>
                    <input id="setting-rerank-top-n" type="number" min="1" max="100" v-model.number="settings.rerankTopN" />
                  </label>
                  <label class="field">
                    <span>检索模式</span>
                    <select id="setting-retrieval-mode" v-model="settings.retrievalMode">
                      <option value="hybrid">Hybrid</option>
                      <option value="vector">Vector</option>
                      <option value="keyword">Keyword</option>
                      <option value="lightrag">LightRAG</option>
                    </select>
                  </label>
                  <label class="field">
                    <span>LightRAG 查询模式</span>
                    <select id="setting-lightrag-query-mode" v-model="settings.lightragQueryMode">
                      <option value="local">local · 细节查询</option>
                      <option value="global">global · 概述查询</option>
                      <option value="hybrid">hybrid · 局部+全局</option>
                      <option value="naive">naive · 基础向量检索</option>
                      <option value="mix">mix · 图谱+向量</option>
                      <option value="bypass">bypass · 直接调用 LLM</option>
                    </select>
                  </label>
                  <label class="field checkbox-line">
                    <input id="setting-use-rerank" type="checkbox" v-model="settings.useRerank" />
                    <span>启用重排序</span>
                  </label>
                  <label class="field checkbox-line">
                    <input id="setting-include-sources" type="checkbox" v-model="settings.includeSources" />
                    <span>返回引用来源</span>
                  </label>
                </div>
              </div>
            </section>

            <section class="settings-group-block settings-category-panel" :class="{ active: activeCategory === 'index' }" :data-settings-category-panel="'index'" :hidden="activeCategory !== 'index'">
              <div class="settings-group-head">
                <div>
                  <h4>索引设置</h4>
                  <p class="setting-sub">这组参数会影响新处理任务；已有文档通常需要重新处理后才会体现。</p>
                </div>
                <span class="settings-impact-chip rebuild-chip">需要重处理</span>
              </div>

              <div class="hint-box warning-box">
                调整分段大小、重叠大小、嵌入维度后，建议重新处理对应文档，避免问答链路继续使用旧索引。
              </div>

              <div class="setting-card static-card">
                <div class="form-grid single-col two-col-grid">
                  <label class="field">
                    <span>分段大小</span>
                    <input id="setting-chunk-size" type="number" min="100" max="4000" v-model.number="settings.chunkSize" />
                  </label>
                  <label class="field">
                    <span>重叠大小</span>
                    <input id="setting-chunk-overlap" type="number" min="0" max="2000" v-model.number="settings.chunkOverlap" />
                  </label>
                  <label class="field">
                    <span>分段单位</span>
                    <select id="setting-chunk-unit" v-model="settings.chunkUnit">
                      <option value="characters">按字符</option>
                    </select>
                  </label>
                  <label class="field">
                    <span>嵌入维度</span>
                    <input id="setting-embedding-dimension" type="text" v-model="settings.embeddingDimension" placeholder="auto 或正整数" />
                  </label>
                  <label class="field">
                    <span>处理超时秒数</span>
                    <input id="setting-processing-timeout-seconds" type="number" min="60" max="7200" v-model.number="settings.processingTimeoutSeconds" />
                  </label>
                </div>
              </div>
            </section>

            <section class="settings-group-block settings-category-panel" :class="{ active: activeCategory === 'graph' }" :data-settings-category-panel="'graph'" :hidden="activeCategory !== 'graph'">
              <div class="settings-group-head">
                <div>
                  <h4>图谱设置</h4>
                  <p class="setting-sub">控制默认子图节点数和焦点展开深度，直接影响右侧图谱第一屏展示。</p>
                </div>
                <span class="settings-impact-chip live-chip">立即生效</span>
              </div>
              <div class="setting-card static-card">
                <div class="form-grid single-col two-col-grid">
                  <label class="field">
                    <span>节点上限</span>
                    <input id="setting-graph-node-limit" type="number" min="4" max="40" v-model.number="settings.graphNodeLimit" />
                  </label>
                  <label class="field">
                    <span>焦点深度</span>
                    <select id="setting-graph-focus-depth" v-model.number="settings.graphFocusDepth">
                      <option value="1">一跳</option>
                      <option value="2">两跳</option>
                    </select>
                  </label>
                </div>
              </div>
            </section>

            <section class="settings-group-block settings-category-panel" :class="{ active: activeCategory === 'advanced' }" :data-settings-category-panel="'advanced'" :hidden="activeCategory !== 'advanced'">
              <div class="settings-group-head">
                <div>
                  <h4>高级设置</h4>
                  <p class="setting-sub">主要用于调节 LightRAG 和 Embedding 接口的吞吐；建议在确认模型与接口稳定后再逐步调大。</p>
                </div>
                <span class="settings-impact-chip muted-chip">谨慎修改</span>
              </div>
              <div class="hint-box">
                这些参数主要影响新处理任务。并发或批次开得过大时，可能引发超时、限流或单次请求体过大；建议按 8 / 64 / 64 作为起点观察。
              </div>
              <div class="setting-card static-card">
                <div class="form-grid single-col two-col-grid">
                  <label class="field">
                    <span>LightRAG LLM 并发</span>
                    <input id="setting-lightrag-llm-max-async" type="number" min="1" max="32" v-model.number="settings.lightragLlmMaxAsync" />
                  </label>
                  <label class="field">
                    <span>LightRAG embedding 批次</span>
                    <input id="setting-lightrag-embedding-batch-num" type="number" min="1" max="256" v-model.number="settings.lightragEmbeddingBatchNum" />
                  </label>
                  <label class="field">
                    <span>Embedding 接口单请求批次</span>
                    <input id="setting-embedding-batch-size" type="number" min="1" max="256" v-model.number="settings.embeddingBatchSize" />
                  </label>
                </div>
              </div>
            </section>
          </div>

          <div id="settings-feedback" class="result-box empty-state">{{ settingsFeedback || '配置尚未保存。' }}</div>
        </article>

        <article class="panel-card">
          <div class="panel-head">
            <div>
              <p class="panel-kicker">Remote Sync</p>
              <h3>远端配置同步</h3>
            </div>
            <div class="inline-actions">
              <button id="load-settings-btn" class="button button-secondary" @click="loadRemoteSettings">从后端读取</button>
              <button id="sync-settings-btn" class="button button-secondary" @click="syncSettingsToRemote">同步到后端</button>
            </div>
          </div>
          <div class="hint-box">
            通过 <code>GET /settings/models</code> 与 <code>PUT /settings/models</code>
            同步远端设置。真实 URL 与 Key 仍应保留在服务端。
          </div>
          <pre id="remote-settings-box" class="code-box">{{ remoteSettings || '尚未读取远端配置。' }}</pre>
          <div class="sub-panel">
            <div class="sub-panel-head">
              <h4>调试代理</h4>
              <label class="field checkbox-line toggle-line">
                <input id="debug-proxy-toggle" type="checkbox" v-model="debug.enabled" @change="updateDebugState" />
                <span>临时覆盖 <code>llm_api_url</code> / <code>llm_api_key</code></span>
              </label>
            </div>
            <div class="hint-box warning-box">
              这里的 URL / Key 仅用于当前浏览器调试会话，刷新页面后不会持久保存。
            </div>
            <div class="form-grid single-col">
              <label class="field">
                <span>调试用 LLM API URL</span>
                <input id="debug-llm-api-url" type="url" v-model="debug.llmApiUrl" @input="updateDebugState" placeholder="https://api.example.com/v1" />
              </label>
              <label class="field">
                <span>调试用 LLM API Key</span>
                <input id="debug-llm-api-key" type="password" v-model="debug.llmApiKey" @input="updateDebugState" placeholder="仅本次页面会话使用" />
              </label>
            </div>
            <div class="inline-actions">
              <button id="clear-debug-credentials-btn" class="button button-secondary subtle-btn" @click="clearDebugCredentials">清空调试凭据</button>
            </div>
            <div id="debug-credentials-feedback" class="result-box empty-state">
              {{ debugFeedback || '这里会显示调试 URL / Key 的状态说明，也可以随时清空。' }}
            </div>
          </div>
        </article>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, defineProps, defineEmits } from 'vue';

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({
      apiBase: "http://localhost:8000/api/v1",
      llmModel: "deepseek",
      embeddingModel: "BAAI/bge-m3",
      rerankModel: "Qwen/Qwen3-Reranker-8B",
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
    })
  }
});

const emit = defineEmits(['saveSettings', 'loadRemoteSettings', 'syncSettingsToRemote', 'pingApi', 'openSettingsModal']);

const activeCategory = ref('resources');
const apiStatusText = ref('等待检测后端接口状态。');
const settingsFeedback = ref('');
const remoteSettings = ref('');
const debug = ref({
  enabled: false,
  llmApiUrl: "",
  llmApiKey: ""
});
const debugFeedback = ref('');

const settingsCategories = [
  { key: 'resources', label: '资源设置' },
  { key: 'retrieval', label: '检索设置' },
  { key: 'index', label: '索引设置' },
  { key: 'graph', label: '图谱设置' },
  { key: 'advanced', label: '高级设置' }
];

const setActiveCategory = (category) => {
  activeCategory.value = category;
};

const saveSettings = () => {
  emit('saveSettings', props.settings);
  settingsFeedback.value = '正在保存配置...';
};

const loadRemoteSettings = () => {
  emit('loadRemoteSettings');
  settingsFeedback.value = '正在从后端读取配置...';
};

const syncSettingsToRemote = () => {
  emit('syncSettingsToRemote', props.settings);
  settingsFeedback.value = '正在同步配置到后端...';
};

const pingApi = () => {
  emit('pingApi');
  apiStatusText.value = '正在检测连接...';
};

const openSettingsModal = (setting) => {
  emit('openSettingsModal', setting);
};

const updateDebugState = () => {
  // 这里可以添加调试状态更新逻辑
};

const clearDebugCredentials = () => {
  debug.value = {
    enabled: false,
    llmApiUrl: "",
    llmApiKey: ""
  };
  debugFeedback.value = '调试凭据已清空。';
};
</script>

<style scoped>
/* 样式将在主样式文件中统一管理 */
</style>