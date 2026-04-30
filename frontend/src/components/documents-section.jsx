"use client";

import {
  formatIndexingMode,
  formatShortDate,
  getDocumentProgress,
  getDocumentProgressMessage,
  getDocumentStatus,
  getDocumentStatusText,
  getStatusTone,
  STATUS_FILTER_OPTIONS
} from "../lib/dashboard";
import { FeedbackBanner, FilePreviewList, StatusPill } from "./ui-kit";
import { useEffect, useState } from "react";

const DZ = {
  border: "1px dashed var(--border-dim)",
  background: "var(--bg-app)",
  padding: "14px 16px",
  display: "grid",
  gap: "12px",
  fontFamily: "var(--font-mono)"
};

const dropzoneRow = {
  display: "flex",
  alignItems: "flex-start",
  justifyContent: "space-between",
  gap: "14px"
};

export default function DocumentsSection({
  adminEnabled = false,
  ragFiles,
  setRagFiles,
  lightragFiles,
  setLightragFiles,
  onUpload,
  librarySearch,
  setLibrarySearch,
  libraryStatusFilter,
  setLibraryStatusFilter,
  onRefreshDocuments,
  documentsBusy,
  documentNotice,
  documentsError,
  documentsLoaded,
  filteredDocuments,
  onProcessDocument,
  onRetryDocument,
  onCancelJob,
  onDeleteDocument,
  selectionEnabled = false,
  selectedDocumentIds = [],
  selectionSessionTitle = "当前会话",
  onToggleSelectDocument,
  onSelectVisibleReady,
  onClearSelectedDocuments,
  documentTypes = [],
  documentTypesLoaded = false,
  documentTypesBusy = false,
  documentTypesNotice,
  loadDocumentTypes,
  createDocumentType,
  updateDocumentType,
  deleteDocumentType,
  selectedDocType,
  setSelectedDocType,
  libraryTypeFilter,
  setLibraryTypeFilter,
}) {
  const [editingType, setEditingType] = useState(null);
  const [typeFormName, setTypeFormName] = useState("");
  const [typeFormDesc, setTypeFormDesc] = useState("");
  const [activeTab, setActiveTab] = useState("upload");

  useEffect(() => {
    if (activeTab === "types") {
      loadDocumentTypes();
    }
  }, [activeTab]);

  function handleStartCreate() {
    setEditingType(null);
    setTypeFormName("");
    setTypeFormDesc("");
  }

  function handleStartEdit(type) {
    setEditingType(type);
    setTypeFormName(type.name || "");
    setTypeFormDesc(type.description || "");
  }

  async function handleSaveType() {
    if (editingType) {
      await updateDocumentType(editingType.id, typeFormName, typeFormDesc);
    } else {
      await createDocumentType(typeFormName, typeFormDesc);
    }
    setEditingType(null);
    setTypeFormName("");
    setTypeFormDesc("");
  }

  return (
    <section className="page-stack">
      <div className="modal-tabs">
        {["upload", "library", "types"].map((tab) => (
          <button
            key={tab}
            type="button"
            className={`modal-tab ${activeTab === tab ? "is-active" : ""}`}
            onClick={() => setActiveTab(tab)}
          >
            {tab === "upload" ? "上传" : tab === "library" ? "文档库" : "分类管理"}
          </button>
        ))}
      </div>

      <div className="modal-tab-body">
      {activeTab === "upload" ? (
      <>
      <div className="panel-row">
        <p className="eyebrow" style={{ marginBottom: 0 }}>文档类型</p>
        <div className="action-row">
          <select
            className="compact-select"
            value={selectedDocType}
            onChange={(e) => setSelectedDocType(e.target.value)}
            disabled={!adminEnabled}
          >
            <option value="">无类型（默认）</option>
            {documentTypes.map((dt) => (
              <option key={dt.id} value={dt.id}>
                {dt.name}
              </option>
            ))}
          </select>
          <button
            className="chip-button"
            type="button"
            disabled={!adminEnabled}
            onClick={() => setActiveTab("types")}
          >
            管理
          </button>
        </div>
      </div>

      <div className="split-grid">
        <div style={DZ}>
          <div style={dropzoneRow}>
            <p className="eyebrow" style={{ marginBottom: 0 }}>RAG // 上传</p>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("rag", "docling", selectedDocType)}
              disabled={!adminEnabled}
            >
              上传
            </button>
          </div>

          <label className="field-block">
            <span>选择文件</span>
            <input
              type="file"
              multiple
              disabled={!adminEnabled}
              onChange={(event) => setRagFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList files={ragFiles} emptyText="暂无 RAG 管线待上传文件。" />
        </div>

        <div style={DZ}>
          <div style={dropzoneRow}>
            <p className="eyebrow" style={{ marginBottom: 0 }}>LIGHTRAG // 上传</p>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("lightrag", "docling", selectedDocType)}
              disabled={!adminEnabled}
            >
              上传
            </button>
          </div>

          <label className="field-block">
            <span>选择文件</span>
            <input
              type="file"
              multiple
              disabled={!adminEnabled}
              onChange={(event) => setLightragFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList
            files={lightragFiles}
            emptyText="暂无 LightRAG 管线待上传文件。"
          />
        </div>
      </div>

      {!adminEnabled ? (
        <div className="empty-block">
          <span style={{ fontFamily: "var(--font-mono)", textTransform: "uppercase", letterSpacing: "0.08em", fontSize: "var(--text-xs)" }}>
            需要管理员登录才能上传和管理文档。
          </span>
        </div>
      ) : null}
      </>
      ) : null}

      {activeTab === "types" ? (
      <div style={{ border: "1px solid var(--border-base)", background: "var(--bg-panel)", padding: "16px", display: "grid", gap: "12px" }}>
          <div className="panel-row">
            <p className="eyebrow" style={{ marginBottom: 0 }}>管理文档分类</p>
          </div>

          <div style={{ display: "flex", gap: "8px", alignItems: "flex-end" }}>
            <label className="field-block" style={{ flex: 1 }}>
              <span>名称</span>
              <input
                type="text"
                className="compact-input"
                value={typeFormName}
                onChange={(e) => setTypeFormName(e.target.value)}
                placeholder="如 销售文档"
              />
            </label>
            <label className="field-block" style={{ flex: 2 }}>
              <span>描述</span>
              <input
                type="text"
                className="compact-input"
                value={typeFormDesc}
                onChange={(e) => setTypeFormDesc(e.target.value)}
                placeholder="可选描述信息"
              />
            </label>
            <button
              className="button button-primary"
              type="button"
              onClick={handleSaveType}
              disabled={!typeFormName.trim()}
            >
              {editingType ? "更新" : "创建"}
            </button>
            {editingType ? (
              <button
                className="button button-secondary"
                type="button"
                onClick={() => { setEditingType(null); setTypeFormName(""); setTypeFormDesc(""); }}
              >
                取消
              </button>
            ) : null}
          </div>

          <FeedbackBanner notice={documentTypesNotice} />

          {documentTypes.length ? (
            <div className="table-shell">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>名称</th>
                    <th>描述</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {documentTypes.map((dt) => (
                    <tr key={dt.id}>
                      <td>
                        <div className="table-main">
                          <strong>{dt.name}</strong>
                        </div>
                      </td>
                      <td style={{ fontFamily: "var(--font-mono)", fontSize: "var(--text-sm)", color: "var(--text-muted)" }}>
                        {dt.description || "-"}
                      </td>
                      <td>
                        <div className="table-actions">
                          <button
                            className="chip-button"
                            type="button"
                            onClick={() => handleStartEdit(dt)}
                          >
                            编辑
                          </button>
                          <button
                            className="chip-button danger"
                            type="button"
                            onClick={() => deleteDocumentType(dt.id)}
                          >
                            删除
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-block">暂无文档分类，请在上方创建。</div>
          )}
        </div>
      ) : null}

      {activeTab === "library" ? (
      <div style={{ border: "1px solid var(--border-base)", background: "var(--bg-panel)", padding: "16px", display: "grid", gap: "12px" }}>
        <div className="panel-row">
          <p className="eyebrow" style={{ marginBottom: 0 }}>文档库 // 浏览</p>

          <div className="action-row">
            <input
              className="compact-input"
              type="text"
              value={librarySearch}
              onChange={(event) => setLibrarySearch(event.target.value)}
              placeholder="按名称、类型、解析器、模式筛选..."
            />

            <select
              className="compact-select"
              value={libraryTypeFilter}
              onChange={(event) => setLibraryTypeFilter(event.target.value)}
            >
              <option value="">全部分类</option>
              {documentTypes.map((dt) => (
                <option key={dt.id} value={dt.id}>
                  {dt.name}
                </option>
              ))}
            </select>

            <select
              className="compact-select"
              value={libraryStatusFilter}
              onChange={(event) => setLibraryStatusFilter(event.target.value)}
            >
              {STATUS_FILTER_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>

            <button
              className="button button-secondary"
              type="button"
              onClick={onRefreshDocuments}
              disabled={documentsBusy}
            >
              {documentsBusy ? "刷新中..." : "刷新"}
            </button>
          </div>
        </div>

        {selectionEnabled ? (
          <div className="selection-toolbar">
            <div className="selection-summary">
              <strong>{selectionSessionTitle}</strong>
              <span>已选 {selectedDocumentIds.length} 个就绪文档</span>
            </div>
            <div className="action-row">
              <button className="button button-secondary" type="button" onClick={onSelectVisibleReady}>
                选中可见就绪文档
              </button>
              <button className="button button-secondary" type="button" onClick={onClearSelectedDocuments}>
                清除选择
              </button>
            </div>
          </div>
        ) : null}

        <FeedbackBanner notice={documentNotice} />

        {documentsError ? (
          <div className="empty-block">{documentsError}</div>
        ) : filteredDocuments.length ? (
          <div className="table-shell">
            <table className="data-table">
              <thead>
                <tr>
                  {selectionEnabled ? <th>会话</th> : null}
                  <th>文档</th>
                  <th>分类</th>
                  <th>状态</th>
                  <th>模式</th>
                  <th>进度</th>
                  <th>更新</th>
                  <th>操作</th>
                </tr>
              </thead>

              <tbody>
                {filteredDocuments.map((document) => {
                  const ready = getDocumentStatus(document) === "ready";
                  const checked = selectedDocumentIds.includes(document.id);

                  return (
                  <tr key={document.id}>
                    {selectionEnabled ? (
                      <td>
                        <input
                          type="checkbox"
                          checked={checked}
                          disabled={!ready}
                          onChange={() => onToggleSelectDocument?.(document.id)}
                        />
                      </td>
                    ) : null}
                    <td>
                      <div className="table-main">
                        <strong>{document.name}</strong>
                        <span>
                          {document.file_type.toUpperCase()} &middot; {document.parser}
                        </span>
                      </div>
                    </td>

                    <td style={{ fontFamily: "var(--font-mono)", fontSize: "var(--text-sm)", color: "var(--text-muted)" }}>
                      {document.document_type?.name || "-"}
                    </td>

                    <td>
                      <StatusPill tone={getStatusTone(getDocumentStatus(document))}>
                        {getDocumentStatusText(document)}
                      </StatusPill>
                    </td>

                    <td style={{ fontFamily: "var(--font-mono)", fontSize: "var(--text-sm)" }}>
                      {formatIndexingMode(document.current_indexing_type)}
                    </td>

                    <td>
                      <div className="progress-stack">
                        <div className="progress-bar">
                          <span style={{ width: `${getDocumentProgress(document)}%` }} />
                        </div>
                        <small>{getDocumentProgressMessage(document)}</small>
                      </div>
                    </td>

                    <td style={{ fontFamily: "var(--font-mono)", fontSize: "var(--text-sm)", color: "var(--text-muted)" }}>
                      {formatShortDate(document.updated_at)}
                    </td>

                    <td>
                      <div className="table-actions">
                        <button
                          className="chip-button"
                          type="button"
                          onClick={() => onProcessDocument(document.id, "rag")}
                          disabled={!adminEnabled}
                        >
                          RAG
                        </button>
                        <button
                          className="chip-button"
                          type="button"
                          onClick={() => onProcessDocument(document.id, "lightrag")}
                          disabled={!adminEnabled}
                        >
                          LIGHTRAG
                        </button>
                        {document.latest_job?.status === "failed" && document.latest_job?.id ? (
                          <button
                            className="chip-button"
                            type="button"
                            onClick={() => onRetryDocument(document.id, document.latest_job.id)}
                            disabled={!adminEnabled}
                          >
                            重试
                          </button>
                        ) : null}
                        {(document.latest_job?.status === "queued" ||
                          document.latest_job?.status === "processing") &&
                        document.latest_job?.id ? (
                          <button
                            className="chip-button"
                            type="button"
                            onClick={() => onCancelJob(document.latest_job.id)}
                            disabled={!adminEnabled}
                          >
                            取消
                          </button>
                        ) : null}
                        <button
                          className="chip-button danger"
                          type="button"
                          onClick={() => onDeleteDocument(document.id)}
                          disabled={!adminEnabled}
                        >
                          删除
                        </button>
                      </div>
                    </td>
                  </tr>
                )})}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-block">
            {documentsLoaded
              ? "没有匹配当前筛选条件的文档。"
              : "加载文档库以查看文件。"}
          </div>
        )}
      </div>
      ) : null}
      </div>
    </section>
  );
}
