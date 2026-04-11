<template>
  <div id="auth-gate" class="auth-gate" :class="{ 'is-open': isOpen }" :aria-hidden="!isOpen">
    <div class="auth-gate-shell">
      <section class="auth-gate-copy">
        <div class="auth-copy-top">
          <span class="brand-kicker">Enterprise Knowledge Graph</span>
          <p class="auth-overline">Editorial Retrieval Cockpit</p>
        </div>

        <div class="auth-copy-grid">
          <div class="auth-copy-main">
            <h1>登录后进入知识图谱指挥舱</h1>
            <p>
              把文档接入、知识问答、LightRAG 图谱联动和模型设置放进一个连续工作流。
              主页以工作台为中心，优先突出当前会话、已选文档、检索问答和图谱联动结果。
            </p>
          </div>

          <div class="auth-gate-points">
            <div class="auth-gate-point">
              <strong>问答与引用联动</strong>
              <span>可选定 ready 文档后发起问答，不选择时默认检索当前集合，同时保留引用与图谱视角。</span>
            </div>
            <div class="auth-gate-point">
              <strong>双通道接入</strong>
              <span>RAG 与 LightRAG 仍保留独立处理入口，问答端默认使用当前集合内的 ready 文档。</span>
            </div>
            <div class="auth-gate-point">
              <strong>服务端模型配置</strong>
              <span>主页保留模型状态与接口检测入口，但不把真实凭据暴露给浏览器。</span>
            </div>
          </div>
        </div>

        <div class="auth-gate-metrics">
          <div class="auth-metric">
            <span>工作区</span>
            <strong>会话 / 文档 / 图谱</strong>
          </div>
          <div class="auth-metric">
            <span>检索模式</span>
            <strong>RAG / LightRAG</strong>
          </div>
          <div class="auth-metric">
            <span>控制平面</span>
            <strong>模型设置与远端同步</strong>
          </div>
        </div>
      </section>

      <section class="auth-gate-panel">
        <div class="brand auth-gate-brand">
          <div class="brand-logo">EKG</div>
          <div class="brand-copy">
            <span class="brand-kicker">Secure Access</span>
            <h2>登录企业知识工作台</h2>
            <p>使用已有账号进入首页。</p>
          </div>
        </div>

        <div class="auth-panel-note">
          登录成功后才会显示主页，左侧导航、工作台、文档中心与模型设置统一在同一张画布中展开。
        </div>

        <div class="auth-form auth-form-gate">
          <label class="field">
            <span>账号</span>
            <input id="auth-username" type="text" v-model="username" placeholder="admin" autocomplete="username" />
          </label>
          <label class="field">
            <span>密码</span>
            <input id="auth-password" type="password" v-model="password" placeholder="请输入密码" autocomplete="current-password" />
          </label>
        </div>

        <div class="inline-actions auth-actions auth-gate-actions">
          <button id="auth-login-btn" class="button button-primary" @click="login">登录并进入主页</button>
          <button id="auth-close-btn" class="button button-secondary" @click="close">关闭</button>
        </div>

        <div id="auth-feedback" class="result-box" :class="{ 'empty-state': !feedback, 'success': feedbackTone === 'success', 'error': feedbackTone === 'error', 'warning': feedbackTone === 'warning' }">
          {{ feedback || '请输入账号密码后登录。' }}
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, defineProps, defineEmits } from 'vue';

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  }
});

const emit = defineEmits(['login', 'close']);

const username = ref('');
const password = ref('');
const feedback = ref('');
const feedbackTone = ref('');

const login = () => {
  if (!username.value || !password.value) {
    feedback.value = '请输入用户名和密码。';
    feedbackTone.value = 'error';
    return;
  }
  emit('login', { username: username.value, password: password.value });
};

const close = () => {
  emit('close');
};

const setFeedback = (message, tone) => {
  feedback.value = message;
  feedbackTone.value = tone;
};

defineExpose({
  setFeedback
});
</script>

<style scoped>
/* 样式将在主样式文件中统一管理 */
</style>