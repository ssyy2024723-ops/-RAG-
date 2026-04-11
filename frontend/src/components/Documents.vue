<template>
  <section class="section-grid" id="section-documents">
    <div class="section-shell">
      <div class="grid two-col">
        <article class="panel-card upload-card">
          <div class="panel-head">
            <div>
              <p class="panel-kicker">Document Pipeline</p>
              <h3>上传到 RAG</h3>
            </div>
            <button id="upload-btn" class="button button-primary" @click="uploadFiles('rag')">上传到 RAG</button>
          </div>
          <label class="field">
            <span>选择文件</span>
            <input id="document-files" type="file" multiple @change="handleFileChange('rag')" />
          </label>
          <div 
            id="rag-dropzone" 
            class="dropzone" 
            tabindex="0" 
            role="button" 
            aria-label="拖拽或点击选择 RAG 文件"
            @click="triggerFileInput('rag')"
            @dragover.prevent
            @dragenter.prevent
            @drop="handleDrop('rag', $event)"
          >
            <div class="dropzone-title">拖拽文件到这里</div>
            <div class="dropzone-subtitle">支持批量拖拽，也可点击打开文件选择器</div>
          </div>
          <div class="hint-box">面向知识问答与检索流程，上传后会自动进入对应处理队列。</div>
          <div class="sub-panel">
            <h4>已选文件</h4>
            <div id="selected-files" class="file-list" :class="{ 'empty-state': !selectedFiles['rag']?.length }">
              <div v-if="!selectedFiles['rag']?.length">尚未选择文件。</div>
              <div v-else v-for="(file, index) in selectedFiles['rag']" :key="index" class="file-item">
                <strong>{{ file.name }}</strong>
                <div class="doc-note">{{ formatFileSize(file.size) }}</div>
              </div>
            </div>
          </div>
          <div id="upload-feedback" class="result-box empty-state">{{ uploadFeedback['rag'] || '等待上传。' }}</div>
        </article>

        <article class="panel-card upload-card">
          <div class="panel-head">
            <div>
              <p class="panel-kicker">Graph Enhanced Retrieval</p>
              <h3>上传到 LightRAG</h3>
            </div>
            <button id="upload-lightrag-btn" class="button button-primary" @click="uploadFiles('lightrag')">上传到 LightRAG</button>
          </div>
          <label class="field">
            <span>选择文件</span>
            <input id="lightrag-files" type="file" multiple @change="handleFileChange('lightrag')" />
          </label>
          <div 
            id="lightrag-dropzone" 
            class="dropzone" 
            tabindex="0" 
            role="button" 
            aria-label="拖拽或点击选择 LightRAG 文件"
            @click="triggerFileInput('lightrag')"
            @dragover.prevent
            @dragenter.prevent
            @drop="handleDrop('lightrag', $event)"
          >
            <div class="dropzone-title">拖拽文件到这里</div>
            <div class="dropzone-subtitle">适合图谱增强流程，也支持一次拖入多个文件</div>
          </div>
          <div class="hint-box">用于更强调图谱联动的检索增强工作流，上传后会自动排队处理。</div>
          <div class="sub-panel">
            <h4>已选文件</h4>
            <div id="selected-lightrag-files" class="file-list" :class="{ 'empty-state': !selectedFiles['lightrag']?.length }">
              <div v-if="!selectedFiles['lightrag']?.length">尚未选择 LightRAG 文件。</div>
              <div v-else v-for="(file, index) in selectedFiles['lightrag']" :key="index" class="file-item">
                <strong>{{ file.name }}</strong>
                <div class="doc-note">{{ formatFileSize(file.size) }}</div>
              </div>
            </div>
          </div>
          <div id="upload-lightrag-feedback" class="result-box empty-state">{{ uploadFeedback['lightrag'] || '等待上传。' }}</div>
        </article>
      </div>

      <div class="grid single-grid top-gap">
        <article class="panel-card">
          <div class="panel-head">
            <div>
              <p class="panel-kicker">Library</p>
              <h3>文档库状态</h3>
            </div>
            <button id="refresh-docs-btn" class="button button-secondary" @click="loadDocuments">刷新列表</button>
          </div>
          <div id="document-table-wrap" class="table-wrap" :class="{ 'empty-state': !documentsLoaded || !documents.length }">
            <div v-if="documentsError" class="empty-state">
              文档库读取失败：{{ documentsError }}
            </div>
            <div v-else-if="!documentsLoaded" class="empty-state">
              正在加载文档列表...
            </div>
            <div v-else-if="!documents.length" class="empty-state">
              当前集合还没有文档。
            </div>
            <table v-else class="doc-table">
              <thead>
                <tr>
                  <th>文档名称</th>
                  <th>状态</th>
                  <th>文件类型</th>
                  <th>索引类型</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="doc in documents" :key="doc.id">
                  <td class="doc-name-cell">
                    <strong>{{ doc.name }}</strong>
                  </td>
                  <td>
                    <div class="doc-status-stack">
                      <span class="doc-status" :class="statusTone(doc.status)">{{ statusDisplayLabel(doc) }}</span>
                      <div v-if="doc.failureReason || doc.detail" class="doc-status-detail">
                        {{ doc.failureReason || doc.detail }}
                      </div>
                    </div>
                  </td>
                  <td>{{ doc.fileType.toUpperCase() }}</td>
                  <td>{{ doc.currentIndexingType ? modeLabel(doc.currentIndexingType) : '尚未生成索引' }}</td>
                  <td>
                    <div class="inline-actions doc-actions">
                      <button class="mini-btn" @click="deleteDocument(doc.id)">删除</button>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div id="document-action-feedback" class="result-box empty-state">{{ documentActionFeedback || '文档处理、删除和失败原因会在这里更新。' }}</div>
        </article>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, defineProps, defineEmits } from 'vue';

const props = defineProps({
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
  }
});

const emit = defineEmits(['uploadFiles', 'loadDocuments', 'deleteDocument']);

const selectedFiles = ref({
  rag: [],
  lightrag: []
});

const uploadFeedback = ref({
  rag: '',
  lightrag: ''
});

const documentActionFeedback = ref('');

const handleFileChange = (mode, event) => {
  const files = event.target.files;
  if (files.length) {
    selectedFiles.value[mode] = Array.from(files);
  }
};

const handleDrop = (mode, event) => {
  event.preventDefault();
  const files = event.dataTransfer.files;
  if (files.length) {
    selectedFiles.value[mode] = Array.from(files);
  }
};

const triggerFileInput = (mode) => {
  const inputId = mode === 'rag' ? 'document-files' : 'lightrag-files';
  document.getElementById(inputId).click();
};

const uploadFiles = (mode) => {
  if (!selectedFiles.value[mode].length) {
    uploadFeedback.value[mode] = '请先选择文件。';
    return;
  }
  emit('uploadFiles', { mode, files: selectedFiles.value[mode] });
  uploadFeedback.value[mode] = '正在上传...';
  // 上传完成后清空选择
  selectedFiles.value[mode] = [];
};

const loadDocuments = () => {
  emit('loadDocuments');
  documentActionFeedback.value = '正在刷新文档列表...';
};

const deleteDocument = (docId) => {
  emit('deleteDocument', docId);
  documentActionFeedback.value = '正在删除文档...';
};

const formatFileSize = (size) => {
  if (size < 1024) return size + ' B';
  if (size < 1024 * 1024) return (size / 1024).toFixed(1) + ' KB';
  return (size / (1024 * 1024)).toFixed(1) + ' MB';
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
</script>

<style scoped>
/* 样式将在主样式文件中统一管理 */
</style>