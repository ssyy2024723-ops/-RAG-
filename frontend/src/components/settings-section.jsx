"use client";

import { useState } from "react";
import {
  LIGHTRAG_QUERY_OPTIONS,
  PARSER_OPTIONS,
  RETRIEVAL_OPTIONS,
  summarizeRole
} from "../lib/dashboard";
import { CheckBlock, FeedbackBanner, FieldBlock } from "./ui-kit";

function maskKey(value) {
  if (!value) return "未配置";
  return value.slice(0, 6) + "..." + value.slice(-4);
}

function ModelRegion({ title, subtitle, settingsReadonly, fields, onUpdate }) {
  const [editing, setEditing] = useState(false);
  const [local, setLocal] = useState(() => {
    const m = {};
    fields.forEach((f) => { m[f.key] = f.value; });
    return m;
  });

  function openEdit() {
    const m = {};
    fields.forEach((f) => { m[f.key] = f.value; });
    setLocal(m);
    setEditing(true);
  }

  function handleSave() {
    Object.entries(local).forEach(([k, v]) => onUpdate(k, v));
    setEditing(false);
  }

  return (
    <>
      <div style={{
        border: "1px solid var(--border-base)",
        background: "var(--bg-surface)",
        padding: "16px",
        display: "grid",
        gap: "8px",
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <strong style={{ fontFamily: "var(--font-mono)", fontSize: "0.85rem", textTransform: "uppercase", letterSpacing: "0.04em" }}>
              {title}
            </strong>
            <p style={{ margin: "2px 0 0", fontSize: "0.72rem", color: "var(--text-muted)" }}>{subtitle}</p>
          </div>
          <button
            className="chip-button"
            type="button"
            onClick={openEdit}
            disabled={settingsReadonly}
          >
            编辑
          </button>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "6px 20px", fontSize: "0.76rem", color: "var(--text-secondary)" }}>
          {fields.map((f) => (
            <span key={f.key} style={{ fontFamily: "var(--font-mono)" }}>
              <span style={{ color: "var(--text-muted)" }}>{f.label}: </span>
              {f.type === "password"
                ? maskKey(f.value)
                : (f.value || "—")}
            </span>
          ))}
        </div>
      </div>

      {editing ? (
        <div
          style={{
            position: "fixed", inset: 0, zIndex: 50,
            display: "flex", alignItems: "center", justifyContent: "center",
            background: "rgba(0,0,0,0.7)",
          }}
          onClick={() => setEditing(false)}
        >
          <form
            style={{
              background: "var(--bg-panel)",
              border: "1px solid var(--border-base)",
              padding: "24px",
              width: "min(480px, calc(100vw - 40px))",
              display: "grid",
              gap: "14px",
            }}
            onClick={(e) => e.stopPropagation()}
            onSubmit={(e) => { e.preventDefault(); handleSave(); }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div>
                <p className="eyebrow">配置 // {title}</p>
                <h3 style={{ fontSize: "1rem", margin: 0 }}>{subtitle}</h3>
              </div>
              <button className="chip-button" type="button" onClick={() => setEditing(false)}>
                关闭
              </button>
            </div>

            {fields.map((f) => (
              <label key={f.key} style={{ display: "grid", gap: "4px" }}>
                <span style={{ fontSize: "0.78rem", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
                  {f.label}
                </span>
                {f.type === "select" ? (
                  <select
                    className="compact-select"
                    style={{ width: "100%" }}
                    value={local[f.key] ?? ""}
                    onChange={(e) => setLocal((prev) => ({ ...prev, [f.key]: e.target.value }))}
                  >
                    {f.options.map((o) => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </select>
                ) : (
                  <input
                    className="compact-input"
                    style={{ width: "100%" }}
                    type={f.type}
                    value={local[f.key] ?? ""}
                    placeholder={f.placeholder}
                    onChange={(e) => setLocal((prev) => ({ ...prev, [f.key]: e.target.value }))}
                  />
                )}
              </label>
            ))}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px", paddingTop: "4px" }}>
              <button className="button button-secondary" type="button" onClick={() => setEditing(false)}>
                取消
              </button>
              <button className="button button-primary" type="submit">
                保存
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </>
  );
}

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
  const [activeTab, setActiveTab] = useState("sync");

  return (
    <section className="page-stack">
      <div className="modal-tabs">
        {["sync", "model", "retrieval"].map((tab) => (
          <button
            key={tab}
            type="button"
            className={`modal-tab ${activeTab === tab ? "is-active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab === "sync" ? "同步管理" : tab === "model" ? "模型配置" : "检索配置"}
          </button>
        ))}
      </div>

      <div className="modal-tab-body">

      {activeTab === "sync" ? (<>
      <article className="settings-sync-block">
        <header className="sync-header">
          <div>
            <p className="eyebrow">系统 // 状态</p>
            <h3>管理同步面板</h3>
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
            匿名 — 只读。需要管理员登录才能编辑或同步。
          </p>
        ) : null}
      </article>

      <div className="split-grid">
        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">策略 // 客户端</p>
            <h3>客户端策略</h3>
          </header>
          <div className="settings-block-body">
            <p className="eyebrow">客户端调试覆盖已移除，请使用服务端设置。</p>
          </div>
        </article>

        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">快照 // 服务端</p>
            <h3>服务端快照</h3>
          </header>
          <pre className="code-preview">{remoteSettingsPreview}</pre>
        </article>
      </div>
      </>
      ) : null}

      {activeTab === "model" ? (
        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">配置 // 模型</p>
            <h3>模型配置</h3>
          </header>

          <div style={{ display: "flex", flexDirection: "column", gap: "12px", padding: "0 20px 20px" }}>
            <ModelRegion
              title="聊天 Agent"
              subtitle="LLM 对话模型"
              settingsReadonly={settingsReadonly}
              fields={[
                { key: "llmModel", label: "模型名称", value: settings.llmModel, type: "text", placeholder: "deepseek-v4-pro" },
                { key: "llmApiBase", label: "API Base", value: settings.llmApiBase, type: "url", placeholder: "https://api.deepseek.com/v1" },
                { key: "llmApiKey", label: "API Key", value: settings.llmApiKey, type: "password", placeholder: "sk-..." },
              ]}
              onUpdate={updateSetting}
            />

            <ModelRegion
              title="向量模型"
              subtitle="Embedding 嵌入模型"
              settingsReadonly={settingsReadonly}
              fields={[
                { key: "embeddingModel", label: "模型名称", value: settings.embeddingModel, type: "text", placeholder: "BAAI/bge-m3" },
                { key: "embeddingApiBase", label: "API Base", value: settings.embeddingApiBase, type: "url", placeholder: "https://api.siliconflow.cn/v1" },
                { key: "embeddingApiKey", label: "API Key", value: settings.embeddingApiKey, type: "password", placeholder: "sk-..." },
              ]}
              onUpdate={updateSetting}
            />

            <ModelRegion
              title="重排序模型"
              subtitle="Rerank 重排序模型"
              settingsReadonly={settingsReadonly}
              fields={[
                { key: "rerankModel", label: "模型名称", value: settings.rerankModel, type: "text", placeholder: "Qwen/Qwen3-Reranker-8B" },
                { key: "rerankApiBase", label: "API Base", value: settings.rerankApiBase, type: "url", placeholder: "" },
                { key: "rerankApiKey", label: "API Key", value: settings.rerankApiKey, type: "password", placeholder: "sk-..." },
              ]}
              onUpdate={updateSetting}
            />

            <ModelRegion
              title="系统"
              subtitle="后端 API 与解析器"
              settingsReadonly={settingsReadonly}
              fields={[
                { key: "apiBase", label: "后端 API", value: settings.apiBase, type: "url", placeholder: "http://localhost:8000/api/v1" },
                { key: "parser", label: "解析器", value: settings.parser, type: "select", options: PARSER_OPTIONS },
              ]}
              onUpdate={updateSetting}
            />
          </div>
        </article>
      ) : null}

      {activeTab === "retrieval" ? (
        <article className="settings-config-block">
          <header className="settings-block-header">
            <p className="eyebrow">配置 // 检索</p>
            <h3>检索配置</h3>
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
      ) : null}
      </div>
    </section>
  );
}
