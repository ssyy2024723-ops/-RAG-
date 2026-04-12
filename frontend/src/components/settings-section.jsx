"use client";

import {
  LIGHTRAG_QUERY_OPTIONS,
  PARSER_OPTIONS,
  RETRIEVAL_OPTIONS,
  summarizeRole
} from "../lib/dashboard";
import { CheckBlock, FeedbackBanner, FieldBlock, MetricCard } from "./ui-kit";

export default function SettingsSection({
  settings,
  updateSetting,
  debugSettings,
  updateDebugSetting,
  settingsNotice,
  apiStatusText,
  auth,
  onPingApi,
  onLoadRemoteSettings,
  onSaveLocalSettings,
  onSyncRemoteSettings,
  remoteSettingsPreview
}) {
  return (
    <section className="page-stack">
      <article className="panel-card">
        <div className="panel-row">
          <div>
            <p className="eyebrow">远程控制</p>
            <h3>检查并同步后端运行配置</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onPingApi}>
              检查 API
            </button>
            <button className="button button-secondary" type="button" onClick={onLoadRemoteSettings}>
              加载远端
            </button>
            <button className="button button-secondary" type="button" onClick={onSaveLocalSettings}>
              保存本地
            </button>
            <button className="button button-primary" type="button" onClick={onSyncRemoteSettings}>
              同步远端
            </button>
          </div>
        </div>

        <FeedbackBanner notice={settingsNotice} />

        <div className="meta-grid">
          <MetricCard label="后端 API" value={settings.apiBase} />
          <MetricCard label="当前权限" value={summarizeRole(auth)} />
          <MetricCard label="接口状态" value={apiStatusText} />
        </div>
      </article>

      <div className="split-grid settings-grid">
        <article className="panel-card">
          <p className="eyebrow">连接配置</p>
          <h3>模型地址与解析器选择</h3>

          <div className="settings-fields">
            <FieldBlock label="后端 API">
              <input
                type="url"
                value={settings.apiBase}
                onChange={(event) => updateSetting("apiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="解析器">
              <select value={settings.parser} onChange={(event) => updateSetting("parser", event.target.value)}>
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
              />
            </FieldBlock>

            <FieldBlock label="LLM API 地址">
              <input
                type="url"
                value={settings.llmApiBase}
                onChange={(event) => updateSetting("llmApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LLM API Key">
              <input
                type="password"
                value={settings.llmApiKey}
                onChange={(event) => updateSetting("llmApiKey", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 模型">
              <input
                type="text"
                value={settings.embeddingModel}
                onChange={(event) => updateSetting("embeddingModel", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding API 地址">
              <input
                type="url"
                value={settings.embeddingApiBase}
                onChange={(event) => updateSetting("embeddingApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding API Key">
              <input
                type="password"
                value={settings.embeddingApiKey}
                onChange={(event) => updateSetting("embeddingApiKey", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank 模型">
              <input
                type="text"
                value={settings.rerankModel}
                onChange={(event) => updateSetting("rerankModel", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API 地址">
              <input
                type="url"
                value={settings.rerankApiBase}
                onChange={(event) => updateSetting("rerankApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API Key">
              <input
                type="password"
                value={settings.rerankApiKey}
                onChange={(event) => updateSetting("rerankApiKey", event.target.value)}
              />
            </FieldBlock>
          </div>
        </article>

        <article className="panel-card">
          <p className="eyebrow">检索参数</p>
          <h3>切分、重排与图谱深度</h3>

          <div className="settings-fields">
            <FieldBlock label="检索文档数">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.retrievalDocumentCount}
                onChange={(event) => updateSetting("retrievalDocumentCount", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Top K 片段">
              <input
                type="number"
                min="1"
                max="20"
                value={settings.topKChunks}
                onChange={(event) => updateSetting("topKChunks", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank Top N">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.rerankTopN}
                onChange={(event) => updateSetting("rerankTopN", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="检索模式">
              <select
                value={settings.retrievalMode}
                onChange={(event) => updateSetting("retrievalMode", event.target.value)}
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
            />

            <CheckBlock
              label="返回来源"
              checked={settings.includeSources}
              onChange={(event) => updateSetting("includeSources", event.target.checked)}
            />

            <FieldBlock label="Chunk 大小">
              <input
                type="number"
                min="100"
                max="4000"
                value={settings.chunkSize}
                onChange={(event) => updateSetting("chunkSize", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Chunk 重叠">
              <input
                type="number"
                min="0"
                max="2000"
                value={settings.chunkOverlap}
                onChange={(event) => updateSetting("chunkOverlap", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 维度">
              <input
                type="text"
                value={settings.embeddingDimension}
                onChange={(event) => updateSetting("embeddingDimension", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="处理超时（秒）">
              <input
                type="number"
                min="60"
                max="7200"
                value={settings.processingTimeoutSeconds}
                onChange={(event) => updateSetting("processingTimeoutSeconds", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="图谱节点上限">
              <input
                type="number"
                min="4"
                max="40"
                value={settings.graphNodeLimit}
                onChange={(event) => updateSetting("graphNodeLimit", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="图谱聚焦深度">
              <input
                type="number"
                min="1"
                max="2"
                value={settings.graphFocusDepth}
                onChange={(event) => updateSetting("graphFocusDepth", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG LLM 最大并发">
              <input
                type="number"
                min="1"
                max="32"
                value={settings.lightragLlmMaxAsync}
                onChange={(event) => updateSetting("lightragLlmMaxAsync", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG Embedding 批量数">
              <input
                type="number"
                min="1"
                max="256"
                value={settings.lightragEmbeddingBatchNum}
                onChange={(event) => updateSetting("lightragEmbeddingBatchNum", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding 批大小">
              <input
                type="number"
                min="1"
                max="256"
                value={settings.embeddingBatchSize}
                onChange={(event) => updateSetting("embeddingBatchSize", event.target.value)}
              />
            </FieldBlock>
          </div>
        </article>
      </div>

      <div className="split-grid settings-grid">
        <article className="panel-card">
          <p className="eyebrow">调试覆盖</p>
          <h3>临时聊天调试接口</h3>

          <div className="settings-fields">
            <CheckBlock
              label="启用调试覆盖"
              checked={debugSettings.enabled}
              onChange={(event) => updateDebugSetting("enabled", event.target.checked)}
            />

            <FieldBlock label="调试 LLM API URL">
              <input
                type="url"
                value={debugSettings.llmApiUrl}
                onChange={(event) => updateDebugSetting("llmApiUrl", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="调试 LLM API Key">
              <input
                type="password"
                value={debugSettings.llmApiKey}
                onChange={(event) => updateDebugSetting("llmApiKey", event.target.value)}
              />
            </FieldBlock>
          </div>
        </article>

        <article className="panel-card">
          <p className="eyebrow">远端快照</p>
          <h3>后端设置预览</h3>
          <pre className="code-preview">{remoteSettingsPreview}</pre>
        </article>
      </div>
    </section>
  );
}
