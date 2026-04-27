"use client";

import {
  LIGHTRAG_QUERY_OPTIONS,
  PARSER_OPTIONS,
  RETRIEVAL_OPTIONS,
  summarizeRole
} from "../lib/dashboard";
import { CheckBlock, FeedbackBanner, FieldBlock } from "./ui-kit";

export default function SettingsSection({
  adminEnabled,
  settings,
  updateSetting,
  settingsNotice,
  apiStatusText,
  auth,
  onPingApi,
  onLoadRemoteSettings,
  onSaveLocalSettings,
  onSyncRemoteSettings,
  remoteSettingsPreview
}) {
  const settingsReadonly = !adminEnabled;

  return (
    <section className="page-stack">
      <article className="settings-sync-block">
        <header className="sync-header">
          <div>
            <p className="eyebrow">SYS // STATUS</p>
            <h3>ADMIN SYNC PANEL</h3>
          </div>
          <div className="sync-actions">
            <button className="button button-secondary" type="button" onClick={onPingApi}>
              检查 API
            </button>
            <button className="button button-secondary" type="button" onClick={onLoadRemoteSettings}>
              读取后端
            </button>
            <button
              className="button button-secondary"
              type="button"
              onClick={onSaveLocalSettings}
              disabled={settingsReadonly}
            >
              保存本地
            </button>
            <button
              className="button button-primary"
              type="button"
              onClick={onSyncRemoteSettings}
              disabled={settingsReadonly}
            >
              同步后端
            </button>
          </div>
        </header>

        <div className="sync-metrics">
          <div className="sync-metric">
            <span className="sync-metric-label">API 端点</span>
            <span className="sync-metric-value">{settings.apiBase}</span>
          </div>
          <div className="sync-metric">
            <span className="sync-metric-label">身份</span>
            <span className="sync-metric-value">{summarizeRole(auth)}</span>
          </div>
          <div className="sync-metric">
            <span className="sync-metric-label">连接</span>
            <span className="sync-metric-value">{apiStatusText}</span>
          </div>
        </div>

        <div className="sync-notice">
          <FeedbackBanner notice={settingsNotice} />
        </div>

        {settingsReadonly ? (
          <p className="sync-readonly-banner">
            ANONYMOUS — READ-ONLY. ADMIN LOGIN REQUIRED TO EDIT OR SYNC.
          </p>
        ) : null}
      </article>

      <div className="split-grid">
        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">CFG // MODEL</p>
            <h3>MODEL CONFIGURATION</h3>
          </header>

          <div className="settings-field-grid">
            <FieldBlock label="后端 API">
              <input
                type="url"
                value={settings.apiBase}
                onChange={(event) => updateSetting("apiBase", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="解析器">
              <select
                value={settings.parser}
                onChange={(event) => updateSetting("parser", event.target.value)}
                disabled={settingsReadonly}
              >
                {PARSER_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </FieldBlock>

            <FieldBlock label="LLM 模型">
              <input
                type="text"
                value={settings.llmModel}
                onChange={(event) => updateSetting("llmModel", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="LLM API Base">
              <input
                type="url"
                value={settings.llmApiBase}
                onChange={(event) => updateSetting("llmApiBase", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="LLM API Key" hint={settingsReadonly ? "匿名状态下只读且不展示密钥内容。" : ""}>
              <input
                type="password"
                value={settings.llmApiKey}
                onChange={(event) => updateSetting("llmApiKey", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 模型">
              <input
                type="text"
                value={settings.embeddingModel}
                onChange={(event) => updateSetting("embeddingModel", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Embedding API Base">
              <input
                type="url"
                value={settings.embeddingApiBase}
                onChange={(event) => updateSetting("embeddingApiBase", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock
              label="Embedding API Key"
              hint={settingsReadonly ? "匿名状态下只读且不展示密钥内容。" : ""}
            >
              <input
                type="password"
                value={settings.embeddingApiKey}
                onChange={(event) => updateSetting("embeddingApiKey", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Rerank 模型">
              <input
                type="text"
                value={settings.rerankModel}
                onChange={(event) => updateSetting("rerankModel", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API Base">
              <input
                type="url"
                value={settings.rerankApiBase}
                onChange={(event) => updateSetting("rerankApiBase", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API Key" hint={settingsReadonly ? "匿名状态下只读且不展示密钥内容。" : ""}>
              <input
                type="password"
                value={settings.rerankApiKey}
                onChange={(event) => updateSetting("rerankApiKey", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>
          </div>
        </article>

        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">CFG // RETRIEVAL</p>
            <h3>RETRIEVAL CONFIGURATION</h3>
          </header>

          <div className="settings-field-grid">
            <FieldBlock label="检索文档数">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.retrievalDocumentCount}
                onChange={(event) => updateSetting("retrievalDocumentCount", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Top K Chunk">
              <input
                type="number"
                min="1"
                max="20"
                value={settings.topKChunks}
                onChange={(event) => updateSetting("topKChunks", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Rerank Top N">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.rerankTopN}
                onChange={(event) => updateSetting("rerankTopN", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="检索模式">
              <select
                value={settings.retrievalMode}
                onChange={(event) => updateSetting("retrievalMode", event.target.value)}
                disabled={settingsReadonly}
              >
                {RETRIEVAL_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </FieldBlock>

            <FieldBlock label="LightRAG 查询模式">
              <select
                value={settings.lightragQueryMode}
                onChange={(event) => updateSetting("lightragQueryMode", event.target.value)}
                disabled={settingsReadonly}
              >
                {LIGHTRAG_QUERY_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </FieldBlock>

            <CheckBlock
              label="启用 Rerank"
              checked={settings.useRerank}
              onChange={(event) => updateSetting("useRerank", event.target.checked)}
              disabled={settingsReadonly}
            />

            <CheckBlock
              label="返回来源"
              checked={settings.includeSources}
              onChange={(event) => updateSetting("includeSources", event.target.checked)}
              disabled={settingsReadonly}
            />

            <FieldBlock label="Chunk 大小">
              <input
                type="number"
                min="100"
                max="4000"
                value={settings.chunkSize}
                onChange={(event) => updateSetting("chunkSize", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Chunk 重叠">
              <input
                type="number"
                min="0"
                max="2000"
                value={settings.chunkOverlap}
                onChange={(event) => updateSetting("chunkOverlap", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 维度">
              <input
                type="text"
                value={settings.embeddingDimension}
                onChange={(event) => updateSetting("embeddingDimension", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="处理超时秒数">
              <input
                type="number"
                min="60"
                max="7200"
                value={settings.processingTimeoutSeconds}
                onChange={(event) => updateSetting("processingTimeoutSeconds", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="图谱节点上限">
              <input
                type="number"
                min="4"
                max="40"
                value={settings.graphNodeLimit}
                onChange={(event) => updateSetting("graphNodeLimit", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="图谱聚焦深度">
              <input
                type="number"
                min="1"
                max="2"
                value={settings.graphFocusDepth}
                onChange={(event) => updateSetting("graphFocusDepth", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG LLM 并发数">
              <input
                type="number"
                min="1"
                max="32"
                value={settings.lightragLlmMaxAsync}
                onChange={(event) => updateSetting("lightragLlmMaxAsync", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG Embedding 批量数">
              <input
                type="number"
                min="1"
                max="256"
                value={settings.lightragEmbeddingBatchNum}
                onChange={(event) => updateSetting("lightragEmbeddingBatchNum", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 批大小">
              <input
                type="number"
                min="1"
                max="256"
                value={settings.embeddingBatchSize}
                onChange={(event) => updateSetting("embeddingBatchSize", event.target.value)}
                disabled={settingsReadonly}
              />
            </FieldBlock>
          </div>
        </article>
      </div>

      <div className="split-grid">
        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">POL // CLIENT</p>
            <h3>CLIENT POLICY</h3>
          </header>
          <div className="settings-block-body">
            <p className="eyebrow">Client-side debug overrides were removed. Use server-side settings instead.</p>
          </div>
        </article>

        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">SNAP // SERVER</p>
            <h3>SERVER SNAPSHOT</h3>
          </header>
          <pre className="code-preview">{remoteSettingsPreview}</pre>
        </article>
      </div>
    </section>
  );
}
