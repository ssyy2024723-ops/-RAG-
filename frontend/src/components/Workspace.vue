<template>
  <section class="section-grid active" id="section-workspace">
    <div class="section-shell">
      <div id="workspace-grid" class="workspace-grid" :class="{ 'graph-open': graphPanelOpen, 'graph-collapsed': !graphPanelOpen }">
        <article class="panel-card chat-panel">
          <div class="workspace-toolbar">
            <div class="doc-selector">
              <div class="doc-selector-head">
                <div>
                  <h4>当前会话已选文档</h4>
                  <p class="doc-selector-note">选择 ready 文档可缩小问答范围；不选择时默认检索当前集合。</p>
                </div>
                <div class="inline-actions">
                  <button id="open-doc-picker-btn" class="button button-secondary subtle-btn" @click="openDocPicker">选择文档</button>
                  <button id="refresh-knowledge-docs-btn" class="button button-secondary subtle-btn" @click="refreshDocuments">刷新</button>
                </div>
              </div>
              <div id="conversation-documents" class="knowledge-doc-list">
                <div v-if="documentsError" class="empty-state">
                  文档库读取失败：{{ documentsError }}
                </div>
                <div v-else-if="!documentsLoaded" class="empty-state">
                  正在读取真实文档库...
                </div>
                <div v-else-if="!selectedDocs.length" class="empty-state">
                  {{ readyDocs.length ? '当前未选择文档。提问时会默认泛搜当前集合内全部 ready 文档；如果你只想限定范围，再手动选择文档即可。' : '当前集合还没有可用于问答的 ready 文档，请先上传并完成处理。' }}
                </div>
                <div v-else v-for="doc in selectedDocs" :key="doc.id" class="knowledge-doc-item active">
                  <div class="knowledge-doc-title">
                    <strong>{{ doc.name }}</strong>
                    <span class="doc-status" :class="statusTone(doc.status)">{{ statusDisplayLabel(doc) }}</span>
                  </div>
                  <div class="knowledge-doc-meta">
                    {{ doc.fileType.toUpperCase() }} · {{ doc.currentIndexingType ? `索引: ${modeLabel(doc.currentIndexingType)}` : '已就绪' }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div id="chat-thread" class="chat-thread">
            <div v-if="!activeSession.messages.length" class="chat-empty">
              从下方输入问题开始问答。选择文档只是缩小范围；如果不选文档，会默认泛搜当前集合内全部 ready 文档。
            </div>
            <template v-else>
              <div v-for="(message, index) in activeSession.messages" :key="index" class="chat-message" :class="message.role">
                <div v-if="message.type === 'citation-list'" class="chat-meta">
                  <div class="citation-list">
                    <div v-for="(item, idx) in message.items" :key="idx" class="citation-item" :data-citation-id="item.id" @click="previewCitation(item.id)">
                      <strong>{{ item.document }}</strong>
                      <div>{{ item.summary }}</div>
                    </div>
                  </div>
                </div>
                <template v-else>
                  <div class="chat-role">{{ roleLabel(message.role) }}</div>
                  <div class="chat-bubble">{{ message.text }}</div>
                </template>
              </div>
            </template>
          </div>

          <div class="chat-composer">
            <textarea
              id="chat-question"
              rows="4"
              v-model="chatQuestion"
              placeholder="输入问题，例如：总结这份文档的核心观点，或说明图谱里某个实体与哪些内容相关。"
              @keydown.ctrl.enter="submitChat"
              @keydown.meta.enter="submitChat"
            ></textarea>
            <div class="composer-actions">
              <button id="clear-chat-btn" class="button button-secondary" @click="clearChat">清空对话</button>
              <button id="chat-submit-btn" class="button button-primary" @click="submitChat">发送问题</button>
            </div>
          </div>
        </article>

        <div class="graph-shell">
          <button
            id="graph-toggle-btn"
            class="graph-toggle-btn"
            type="button"
            :aria-expanded="graphPanelOpen"
            aria-controls="graph-panel"
            :aria-label="graphPanelOpen ? '收起知识图谱' : '显示知识图谱'"
            @click="toggleGraphPanel"
          >
            <span class="graph-toggle-icon">KG</span>
            <span class="graph-toggle-label">知识图谱</span>
            <span class="graph-toggle-state" data-graph-toggle-state>{{ graphPanelOpen ? '收起' : '展开' }}</span>
          </button>

          <div class="graph-panel-wrap">
            <article id="graph-panel" class="panel-card right-panel">
              <div class="panel-head">
                <div>
                  <p class="panel-kicker">Knowledge Graph</p>
                  <h3>图谱联动视图</h3>
                </div>
                <div class="inline-actions">
                  <button id="load-graph-btn" class="button button-secondary" @click="loadGraph">加载图谱</button>
                  <button id="export-graph-btn" class="button button-secondary" @click="exportGraph">导出 JSON</button>
                </div>
              </div>

              <div class="graph-toolbar">
                <div class="graph-toolbar-grid">
                  <label class="field no-margin">
                    <span>搜索实体 / 关系 / 关键词</span>
                    <div class="input-row">
                      <input id="graph-search-input" type="text" v-model="graphSearchQuery" placeholder="输入实体名、关系名或关键词" />
                      <button id="graph-search-btn" class="button button-secondary" @click="searchGraph">搜索</button>
                    </div>
                  </label>

                  <div class="graph-action-row">
                    <button id="graph-center-btn" class="button button-secondary subtle-btn" type="button" @click="centerGraphOnFocus">回到焦点</button>
                    <button id="graph-fit-btn" class="button button-secondary subtle-btn" type="button" @click="fitGraphToViewport">适配画布</button>
                    <button id="graph-pin-focus-btn" class="button button-secondary subtle-btn" type="button" @click="pinActiveGraphNode">锁定当前节点</button>
                    <button id="graph-reset-view-btn" class="button button-secondary subtle-btn" type="button" @click="resetGraphViewState">重置视图</button>
                  </div>
                </div>

                <div id="graph-link-status" class="hint-box">完成问答后可同步查看图谱联动结果。</div>

                <div class="graph-toolbar-meta">
                  <div class="graph-focus-chip">当前焦点：<strong id="graph-focus-label">{{ graphFocusLabel }}</strong></div>
                  <div class="graph-focus-chip">语义缩放：<strong id="graph-zoom-state">{{ graphZoomState }}</strong></div>
                  <div class="graph-focus-chip">当前可见：<strong id="graph-visible-count">{{ graphVisibleCount }}</strong></div>
                  <div class="graph-gesture-tip">拖拽移动，滚轮缩放</div>
                </div>

                <div class="graph-filter-row">
                  <label class="graph-filter-control" for="graph-filter-first-hop">
                    <input id="graph-filter-first-hop" type="checkbox" v-model="graphFilterFirstHop" @change="applyGraphFilters" />
                    <span>只看一跳节点</span>
                  </label>
                  <label class="graph-filter-control" for="graph-filter-hide-weak">
                    <input id="graph-filter-hide-weak" type="checkbox" v-model="graphFilterHideWeak" @change="applyGraphFilters" />
                    <span>隐藏弱关系</span>
                  </label>
                  <label class="field no-margin graph-type-filter">
                    <span>实体类型</span>
                    <select id="graph-filter-type" v-model="graphFilterType" @change="applyGraphFilters">
                      <option value="all">全部类型</option>
                    </select>
                  </label>
                </div>

                <div class="graph-legend">
                  <div class="graph-legend-head">
                    <strong>图例</strong>
                    <span>颜色表示实体类型，大小表示重要性，边亮度表示关系强度。</span>
                  </div>
                  <div class="graph-legend-list">
                    <div class="graph-legend-item"><span class="graph-legend-dot person"></span><span>人物</span></div>
                    <div class="graph-legend-item"><span class="graph-legend-dot organization"></span><span>组织</span></div>
                    <div class="graph-legend-item"><span class="graph-legend-dot location"></span><span>地点</span></div>
                    <div class="graph-legend-item"><span class="graph-legend-dot time"></span><span>时间</span></div>
                    <div class="graph-legend-item"><span class="graph-legend-dot concept"></span><span>概念 / 主题</span></div>
                    <div class="graph-legend-item"><span class="graph-legend-dot query"></span><span>查询锚点</span></div>
                  </div>
                </div>
              </div>

              <div class="graph-preview-layout">
                <div id="graph-stage" class="graph-stage" :class="{ 'empty-state': !graphData }">
                  <div v-if="!graphData">尚未加载图谱。</div>
                  <!-- 图谱渲染将在这里实现 -->
                </div>
                <aside class="graph-detail-panel">
                  <div class="graph-detail-head">
                    <div>
                      <p class="panel-kicker">Entity Detail</p>
                      <h4 id="graph-detail-title">{{ graphDetailTitle }}</h4>
                    </div>
                    <span id="graph-detail-type" class="graph-detail-type">{{ graphDetailType }}</span>
                  </div>
                  <div id="graph-detail-meta" class="graph-detail-meta" :class="{ 'empty-state': !graphActiveNode }">
                    {{ graphDetailMeta }}
                  </div>
                  <div class="graph-detail-section">
                    <h5>关系摘要</h5>
                    <div id="graph-detail-summary" class="graph-detail-summary" :class="{ 'empty-state': !graphActiveNode }">
                      {{ graphDetailSummary }}
                    </div>
                  </div>
                  <div id="graph-detail-description" class="hint-box" :class="{ 'empty-state': !graphActiveNode }">
                    {{ graphDetailDescription }}
                  </div>
                  <div class="graph-detail-section">
                    <h5>别名</h5>
                    <div id="graph-detail-aliases" class="graph-tag-list" :class="{ 'empty-state': !graphActiveNode || !graphActiveNode.aliases?.length }">
                      <span v-for="(alias, idx) in graphActiveNode?.aliases" :key="idx" class="tag">{{ alias }}</span>
                      <span v-if="!graphActiveNode || !graphActiveNode.aliases?.length">暂无别名。</span>
                    </div>
                  </div>
                  <div class="graph-detail-section">
                    <h5>关系证据</h5>
                    <div id="graph-detail-evidence" class="result-box" :class="{ 'empty-state': !graphActiveNode }">
                      {{ graphDetailEvidence }}
                    </div>
                  </div>
                </aside>
              </div>
            </article>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, computed, defineProps, defineEmits, onMounted } from 'vue';

const props = defineProps({
  activeSession: {
    type: Object,
    default: () => ({ id: '', title: '', messages: [], selectedDocIds: [] })
  },
  documents: {
    type: Array,
    default: () => []
  },
  documentsLoaded: {
    type: Boolean,
    default: false
  },
  documentsError: {
    type: String,
    default: ''
  },
  graphPanelOpen: {
    type: Boolean,
    default: false
  },
  graphData: {
    type: Object,
    default: null
  },
  graphActiveNode: {
    type: Object,
    default: null
  }
});

const emit = defineEmits([
  'toggleGraph', 'loadGraph', 'exportGraph', 'searchGraph', 
  'centerGraph', 'fitGraph', 'pinGraphNode', 'resetGraph',
  'applyGraphFilters', 'openDocPicker', 'refreshDocuments',
  'submitChat', 'clearChat', 'previewCitation'
]);

const chatQuestion = ref('');
const graphSearchQuery = ref('');
const graphFilterFirstHop = ref(false);
const graphFilterHideWeak = ref(false);
const graphFilterType = ref('all');

const selectedDocs = computed(() => {
  const selectedIds = new Set(props.activeSession.selectedDocIds || []);
  return props.documents.filter(doc => selectedIds.has(doc.id));
});

const readyDocs = computed(() => {
  return props.documents.filter(doc => doc.status === 'ready');
});

const graphFocusLabel = computed(() => {
  return props.graphActiveNode ? props.graphActiveNode.name : '等待加载图谱';
});

const graphZoomState = computed(() => {
  return '结构概览';
});

const graphVisibleCount = computed(() => {
  if (!props.graphData) return '0 节点 / 0 边';
  const nodes = props.graphData.nodes?.length || 0;
  const edges = props.graphData.edges?.length || 0;
  return `${nodes} 节点 / ${edges} 边`;
});

const graphDetailTitle = computed(() => {
  return props.graphActiveNode ? props.graphActiveNode.name : '等待选择节点';
});

const graphDetailType = computed(() => {
  return props.graphActiveNode ? props.graphActiveNode.type : '暂无';
});

const graphDetailMeta = computed(() => {
  if (!props.graphActiveNode) {
    return '点击节点查看别名、提及次数和关联证据。';
  }
  return `提及次数: ${props.graphActiveNode.mentions || 0}`;
});

const graphDetailSummary = computed(() => {
  if (!props.graphActiveNode) {
    return '这里会显示当前节点在图中的核心关系概览。';
  }
  return '关系摘要信息';
});

const graphDetailDescription = computed(() => {
  if (!props.graphActiveNode) {
    return '这里会显示节点说明。';
  }
  return props.graphActiveNode.description || '暂无说明。';
});

const graphDetailEvidence = computed(() => {
  if (!props.graphActiveNode) {
    return '这里会显示与当前节点最相关的关系说明和证据句。';
  }
  return '关系证据信息';
});

const toggleGraphPanel = () => {
  emit('toggleGraph');
};

const loadGraph = () => {
  emit('loadGraph');
};

const exportGraph = () => {
  emit('exportGraph');
};

const searchGraph = () => {
  emit('searchGraph', graphSearchQuery.value);
};

const centerGraphOnFocus = () => {
  emit('centerGraph');
};

const fitGraphToViewport = () => {
  emit('fitGraph');
};

const pinActiveGraphNode = () => {
  emit('pinGraphNode');
};

const resetGraphViewState = () => {
  emit('resetGraph');
};

const applyGraphFilters = () => {
  emit('applyGraphFilters', {
    firstHop: graphFilterFirstHop.value,
    hideWeak: graphFilterHideWeak.value,
    type: graphFilterType.value
  });
};

const openDocPicker = () => {
  emit('openDocPicker');
};

const refreshDocuments = () => {
  emit('refreshDocuments');
};

const submitChat = () => {
  if (!chatQuestion.value.trim()) return;
  emit('submitChat', chatQuestion.value);
  chatQuestion.value = '';
};

const clearChat = () => {
  emit('clearChat');
};

const previewCitation = (citationId) => {
  emit('previewCitation', citationId);
};

const statusTone = (status) => {
  const tones = {
    ready: 'success',
    processing: 'info',
    uploaded: 'neutral',
    failed: 'error'
  };
  return tones[status] || 'neutral';
};

const statusDisplayLabel = (doc) => {
  const labels = {
    ready: '就绪',
    processing: '处理中',
    uploaded: '已上传',
    failed: '失败'
  };
  return labels[doc.status] || doc.status;
};

const modeLabel = (mode) => {
  const labels = {
    rag: 'RAG',
    lightrag: 'LightRAG'
  };
  return labels[mode] || mode;
};

const roleLabel = (role) => {
  const labels = {
    user: '用户',
    assistant: '助手',
    system: '系统'
  };
  return labels[role] || role;
};
</script>

<style scoped>
/* 样式将在主样式文件中统一管理 */
</style>