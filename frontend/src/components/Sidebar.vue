<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand-logo">EKG</div>
      <div class="brand-copy">
        <span class="brand-kicker">Knowledge Deck</span>
        <h1>企业级知识图谱</h1>
        <p>Enterprise Retrieval Workspace</p>
      </div>
    </div>

    <nav class="sidebar-nav">
      <button class="nav-item" :class="{ active: activeSection === 'workspace' }" @click="setActiveSection('workspace')">工作台</button>
      <button class="nav-item" :class="{ active: activeSection === 'documents' }" @click="setActiveSection('documents')">文档中心</button>
      <button class="nav-item" :class="{ active: activeSection === 'settings' }" @click="setActiveSection('settings')">模型设置</button>
    </nav>

    <section class="sidebar-card emphasis-card">
      <div class="card-head">
        <div>
          <h2>当前会话</h2>
          <p class="card-subtext">在这里保持上下文、问答记录和文档选择的一致性。</p>
        </div>
        <button id="new-session-btn" class="button button-secondary subtle-btn" @click="newSession">新建会话</button>
      </div>
      <div id="session-list" class="session-list">
        <div 
          v-for="session in sessions" 
          :key="session.id" 
          class="session-item" 
          :class="{ active: session.id === activeSessionId }"
          @click="setActiveSession(session.id)"
        >
          <strong>{{ session.title }}</strong>
          <div class="session-meta">{{ session.messages.length }} 条消息 · 已选文档 {{ getSessionSelectedDocIds(session).length }}</div>
        </div>
      </div>
    </section>

    <section class="sidebar-card auth-card account-card">
      <div class="card-head">
        <div>
          <h2>账号状态</h2>
          <p id="auth-status-text" class="card-subtext">{{ authStatusText }}</p>
        </div>
        <span class="status-badge">AUTH</span>
      </div>
      <div id="auth-user-meta" class="auth-user-meta" :class="{ 'empty-state': !isAuthenticated }">
        {{ authUserMeta }}
      </div>
      <div class="inline-actions auth-actions">
        <button id="auth-open-btn" class="button button-primary full" @click="openAuthModal">管理员登录</button>
        <button id="auth-logout-btn" class="button button-secondary full" @click="logout" :disabled="!isAuthenticated">退出登录</button>
      </div>
      <div id="auth-panel-feedback" class="result-box empty-state">登录后可在这里查看会话状态与权限提示。</div>
    </section>

    <div class="sidebar-foot">
      <span class="side-status"><i></i> Chat Retrieval Ready</span>
      <span class="side-status"><i></i> Graph Sync Ready</span>
    </div>
  </aside>
</template>

<script setup>
import { computed, defineProps, defineEmits } from 'vue';

const props = defineProps({
  activeSection: {
    type: String,
    default: 'workspace'
  },
  activeSessionId: {
    type: String,
    default: ''
  },
  sessions: {
    type: Array,
    default: () => []
  },
  auth: {
    type: Object,
    default: () => ({ accessToken: '', expiresAt: '', user: null })
  },
  authChecking: {
    type: Boolean,
    default: false
  }
});

const emit = defineEmits(['setSection', 'newSession', 'setSession', 'openAuth', 'logout']);

const isAuthenticated = computed(() => {
  return !!props.auth?.user && !!props.auth?.accessToken;
});

const authStatusText = computed(() => {
  if (props.authChecking) {
    return '正在验证当前登录状态...';
  }
  if (isAuthenticated.value) {
    return `已登录为 ${props.auth.user.username}（${props.auth.user.role}），管理员动作会自动附带令牌。`;
  }
  return '请先登录后进入主页。';
});

const authUserMeta = computed(() => {
  if (props.authChecking) {
    return '正在校验会话，请稍候。';
  }
  if (isAuthenticated.value) {
    const expiry = props.auth.expiresAt ? formatDateTime(props.auth.expiresAt) : '-';
    return `当前用户：${props.auth.user.username} · 角色：${props.auth.user.role} · 过期时间：${expiry}`;
  }
  return '登录成功后将显示当前账号与会话信息。';
});

const setActiveSection = (section) => {
  emit('setSection', section);
};

const newSession = () => {
  emit('newSession');
};

const setActiveSession = (sessionId) => {
  emit('setSession', sessionId);
};

const openAuthModal = () => {
  emit('openAuth');
};

const logout = () => {
  emit('logout');
};

const getSessionSelectedDocIds = (session) => {
  return session.selectedDocIds || [];
};

const formatDateTime = (dateString) => {
  try {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN');
  } catch (error) {
    return dateString;
  }
};
</script>

<style scoped>
/* 样式将在主样式文件中统一管理 */
</style>