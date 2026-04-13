"use client";

import {
  LIGHTRAG_QUERY_OPTIONS,
  PARSER_OPTIONS,
  RETRIEVAL_OPTIONS,
  summarizeRole
} from "../lib/dashboard";
import { CheckBlock, FeedbackBanner, FieldBlock, MetricCard } from "./ui-kit";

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
      <article className="panel-card">
        <div className="panel-row">
          <div>
            <p className="eyebrow">Server Sync</p>
            <h3>查看与同步后端运行设置</h3>
          </div>
          <div className="action-row">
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
        </div>

        <FeedbackBanner notice={settingsNotice} />
        {settingsReadonly ? (
          <p className="eyebrow">
            Anonymous users can only view redacted server settings. Admin login is required to edit or sync them.
          </p>
        ) : null}

        <div className="meta-grid">
          <MetricCard label="后端 API" value={settings.apiBase} />
          <MetricCard label="当前身份" value={summarizeRole(auth)} />
          <MetricCard label="连接状态" value={apiStatusText} />
        </div>
      </article>

      <div className="split-grid settings-grid">
        <article className="panel-card">
          <p className="eyebrow">Model Settings</p>
          <h3>模型连接与基础处理参数</h3>

          <div className="settings-fields">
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

        <article className="panel-card">
          <p className="eyebrow">Retrieval Settings</p>
          <h3>检索、图谱与处理任务参数</h3>

          <div className="settings-fields">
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

      <div className="split-grid settings-grid">
        <article className="panel-card">
          <p className="eyebrow">Client Policy</p>
          <h3>前端调试能力说明</h3>

          <div className="settings-fields">
            <p className="eyebrow">Client-side debug overrides were removed. Use server-side settings instead.</p>
          </div>
        </article>

        <article className="panel-card">
          <p className="eyebrow">Server Snapshot</p>
          <h3>当前后端返回结果</h3>
          <pre className="code-preview">{remoteSettingsPreview}</pre>
        </article>
      </div>
    </section>
  );
}
