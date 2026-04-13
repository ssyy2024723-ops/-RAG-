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
  onClearSelectedDocuments
}) {
  return (
    <section className="page-stack">
      <div className="split-grid">
        <article className="panel-card">
          <div className="panel-row">
            <div>
              <p className="eyebrow">RAG 流程</p>
              <h3>上传用于检索的文档</h3>
            </div>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("rag")}
              disabled={!adminEnabled}
            >
              开始上传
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

          <FilePreviewList files={ragFiles} emptyText="RAG 流程还没有选择文件。" />
        </article>

        <article className="panel-card">
          <div className="panel-row">
            <div>
              <p className="eyebrow">LightRAG 流程</p>
              <h3>上传用于图谱索引的文档</h3>
            </div>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("lightrag")}
              disabled={!adminEnabled}
            >
              开始上传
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
            emptyText="LightRAG 流程还没有选择文件。"
          />
        </article>
      </div>

      {!adminEnabled ? (
        <article className="panel-card">
          <p className="eyebrow">Admin login required for uploads and document management.</p>
        </article>
      ) : null}

      <article className="panel-card">
        <div className="panel-row">
          <div>
            <p className="eyebrow">文档库</p>
            <h3>统一查看全部文件和处理任务</h3>
          </div>

          <div className="action-row">
            <input
              className="compact-input"
              type="text"
              value={librarySearch}
              onChange={(event) => setLibrarySearch(event.target.value)}
              placeholder="按名称、类型、解析器或索引模式搜索"
            />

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
              <span>已选择 {selectedDocumentIds.length} 个就绪文档</span>
            </div>
            <div className="action-row">
              <button className="button button-secondary" type="button" onClick={onSelectVisibleReady}>
                选择当前可用结果
              </button>
              <button className="button button-secondary" type="button" onClick={onClearSelectedDocuments}>
                清空已选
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
                  <th>状态</th>
                  <th>模式</th>
                  <th>进度</th>
                  <th>更新时间</th>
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
                          {document.file_type.toUpperCase()}，解析器 {document.parser}
                        </span>
                      </div>
                    </td>

                    <td>
                      <StatusPill tone={getStatusTone(getDocumentStatus(document))}>
                        {getDocumentStatusText(document)}
                      </StatusPill>
                    </td>

                    <td>{formatIndexingMode(document.current_indexing_type)}</td>

                    <td>
                      <div className="progress-stack">
                        <div className="progress-bar">
                          <span style={{ width: `${getDocumentProgress(document)}%` }} />
                        </div>
                        <small>{getDocumentProgressMessage(document)}</small>
                      </div>
                    </td>

                    <td>{formatShortDate(document.updated_at)}</td>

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
                          LightRAG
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
              ? "没有文档符合当前筛选条件。"
              : "请先加载文档库以查看当前文件。"}
          </div>
        )}
      </article>
    </section>
  );
}
