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
            <p className="eyebrow">Remote Control</p>
            <h3>Check and sync backend runtime settings</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onPingApi}>
              Ping API
            </button>
            <button className="button button-secondary" type="button" onClick={onLoadRemoteSettings}>
              Load remote
            </button>
            <button className="button button-secondary" type="button" onClick={onSaveLocalSettings}>
              Save local
            </button>
            <button className="button button-primary" type="button" onClick={onSyncRemoteSettings}>
              Sync remote
            </button>
          </div>
        </div>

        <FeedbackBanner notice={settingsNotice} />

        <div className="meta-grid">
          <MetricCard label="Backend API" value={settings.apiBase} />
          <MetricCard label="Current access" value={summarizeRole(auth)} />
          <MetricCard label="API status" value={apiStatusText} />
        </div>
      </article>

      <div className="split-grid settings-grid">
        <article className="panel-card">
          <p className="eyebrow">Connections</p>
          <h3>Model endpoints and parser selection</h3>

          <div className="settings-fields">
            <FieldBlock label="Backend API">
              <input
                type="url"
                value={settings.apiBase}
                onChange={(event) => updateSetting("apiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Parser">
              <select value={settings.parser} onChange={(event) => updateSetting("parser", event.target.value)}>
                {PARSER_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </FieldBlock>

            <FieldBlock label="LLM model">
              <input
                type="text"
                value={settings.llmModel}
                onChange={(event) => updateSetting("llmModel", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LLM API base">
              <input
                type="url"
                value={settings.llmApiBase}
                onChange={(event) => updateSetting("llmApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LLM API key">
              <input
                type="password"
                value={settings.llmApiKey}
                onChange={(event) => updateSetting("llmApiKey", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding model">
              <input
                type="text"
                value={settings.embeddingModel}
                onChange={(event) => updateSetting("embeddingModel", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding API base">
              <input
                type="url"
                value={settings.embeddingApiBase}
                onChange={(event) => updateSetting("embeddingApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding API key">
              <input
                type="password"
                value={settings.embeddingApiKey}
                onChange={(event) => updateSetting("embeddingApiKey", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank model">
              <input
                type="text"
                value={settings.rerankModel}
                onChange={(event) => updateSetting("rerankModel", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API base">
              <input
                type="url"
                value={settings.rerankApiBase}
                onChange={(event) => updateSetting("rerankApiBase", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank API key">
              <input
                type="password"
                value={settings.rerankApiKey}
                onChange={(event) => updateSetting("rerankApiKey", event.target.value)}
              />
            </FieldBlock>
          </div>
        </article>

        <article className="panel-card">
          <p className="eyebrow">Retrieval</p>
          <h3>Chunking, reranking, and graph depth</h3>

          <div className="settings-fields">
            <FieldBlock label="Retrieval document count">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.retrievalDocumentCount}
                onChange={(event) => updateSetting("retrievalDocumentCount", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Top K chunks">
              <input
                type="number"
                min="1"
                max="20"
                value={settings.topKChunks}
                onChange={(event) => updateSetting("topKChunks", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Rerank top N">
              <input
                type="number"
                min="1"
                max="100"
                value={settings.rerankTopN}
                onChange={(event) => updateSetting("rerankTopN", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Retrieval mode">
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

            <FieldBlock label="LightRAG query mode">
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
              label="Enable rerank"
              checked={settings.useRerank}
              onChange={(event) => updateSetting("useRerank", event.target.checked)}
            />

            <CheckBlock
              label="Include sources"
              checked={settings.includeSources}
              onChange={(event) => updateSetting("includeSources", event.target.checked)}
            />

            <FieldBlock label="Chunk size">
              <input
                type="number"
                min="100"
                max="4000"
                value={settings.chunkSize}
                onChange={(event) => updateSetting("chunkSize", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Chunk overlap">
              <input
                type="number"
                min="0"
                max="2000"
                value={settings.chunkOverlap}
                onChange={(event) => updateSetting("chunkOverlap", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding dimension">
              <input
                type="text"
                value={settings.embeddingDimension}
                onChange={(event) => updateSetting("embeddingDimension", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Processing timeout seconds">
              <input
                type="number"
                min="60"
                max="7200"
                value={settings.processingTimeoutSeconds}
                onChange={(event) => updateSetting("processingTimeoutSeconds", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Graph node limit">
              <input
                type="number"
                min="4"
                max="40"
                value={settings.graphNodeLimit}
                onChange={(event) => updateSetting("graphNodeLimit", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Graph focus depth">
              <input
                type="number"
                min="1"
                max="2"
                value={settings.graphFocusDepth}
                onChange={(event) => updateSetting("graphFocusDepth", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG LLM max async">
              <input
                type="number"
                min="1"
                max="32"
                value={settings.lightragLlmMaxAsync}
                onChange={(event) => updateSetting("lightragLlmMaxAsync", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="LightRAG embedding batch">
              <input
                type="number"
                min="1"
                max="256"
                value={settings.lightragEmbeddingBatchNum}
                onChange={(event) => updateSetting("lightragEmbeddingBatchNum", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Embedding batch size">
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
          <p className="eyebrow">Debug Override</p>
          <h3>Temporary chat debug endpoint</h3>

          <div className="settings-fields">
            <CheckBlock
              label="Enable debug override"
              checked={debugSettings.enabled}
              onChange={(event) => updateDebugSetting("enabled", event.target.checked)}
            />

            <FieldBlock label="Debug LLM API URL">
              <input
                type="url"
                value={debugSettings.llmApiUrl}
                onChange={(event) => updateDebugSetting("llmApiUrl", event.target.value)}
              />
            </FieldBlock>

            <FieldBlock label="Debug LLM API key">
              <input
                type="password"
                value={debugSettings.llmApiKey}
                onChange={(event) => updateDebugSetting("llmApiKey", event.target.value)}
              />
            </FieldBlock>
          </div>
        </article>

        <article className="panel-card">
          <p className="eyebrow">Remote Snapshot</p>
          <h3>Backend settings preview</h3>
          <pre className="code-preview">{remoteSettingsPreview}</pre>
        </article>
      </div>
    </section>
  );
}
