"use client";

import {
  formatShortDate,
  getDocumentProgress,
  getDocumentProgressMessage,
  getDocumentStatus,
  getDocumentStatusText,
  getStatusTone
} from "../lib/dashboard";
import { FeedbackBanner, FilePreviewList, StatusPill } from "./ui-kit";

const STATUS_OPTIONS = ["all", "ready", "uploaded", "queued", "processing", "failed", "cancelled"];

export default function DocumentsSection({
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
  onDeleteDocument
}) {
  return (
    <section className="page-stack">
      <div className="split-grid">
        <article className="panel-card">
          <div className="panel-row">
            <div>
              <p className="eyebrow">RAG Pipeline</p>
              <h3>Upload files for retrieval</h3>
            </div>
            <button className="button button-primary" type="button" onClick={() => onUpload("rag")}>
              Start RAG upload
            </button>
          </div>

          <label className="field-block">
            <span>Choose files</span>
            <input
              type="file"
              multiple
              onChange={(event) => setRagFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList files={ragFiles} emptyText="No files selected for the RAG pipeline." />
        </article>

        <article className="panel-card">
          <div className="panel-row">
            <div>
              <p className="eyebrow">LightRAG Pipeline</p>
              <h3>Upload files for graph-centric indexing</h3>
            </div>
            <button className="button button-primary" type="button" onClick={() => onUpload("lightrag")}>
              Start LightRAG upload
            </button>
          </div>

          <label className="field-block">
            <span>Choose files</span>
            <input
              type="file"
              multiple
              onChange={(event) => setLightragFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList
            files={lightragFiles}
            emptyText="No files selected for the LightRAG pipeline."
          />
        </article>
      </div>

      <article className="panel-card">
        <div className="panel-row">
          <div>
            <p className="eyebrow">Document Library</p>
            <h3>Monitor every file and processing job</h3>
          </div>

          <div className="action-row">
            <input
              className="compact-input"
              type="text"
              value={librarySearch}
              onChange={(event) => setLibrarySearch(event.target.value)}
              placeholder="Search by name, type, parser, or indexing mode"
            />

            <select
              className="compact-select"
              value={libraryStatusFilter}
              onChange={(event) => setLibraryStatusFilter(event.target.value)}
            >
              {STATUS_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>

            <button
              className="button button-secondary"
              type="button"
              onClick={onRefreshDocuments}
              disabled={documentsBusy}
            >
              {documentsBusy ? "Refreshing..." : "Refresh"}
            </button>
          </div>
        </div>

        <FeedbackBanner notice={documentNotice} />

        {documentsError ? (
          <div className="empty-block">{documentsError}</div>
        ) : filteredDocuments.length ? (
          <div className="table-shell">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Status</th>
                  <th>Mode</th>
                  <th>Progress</th>
                  <th>Updated</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredDocuments.map((document) => (
                  <tr key={document.id}>
                    <td>
                      <div className="table-main">
                        <strong>{document.name}</strong>
                        <span>
                          {document.file_type.toUpperCase()} and parser {document.parser}
                        </span>
                      </div>
                    </td>

                    <td>
                      <StatusPill tone={getStatusTone(getDocumentStatus(document))}>
                        {getDocumentStatusText(document)}
                      </StatusPill>
                    </td>

                    <td>{document.current_indexing_type || "-"}</td>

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
                        >
                          RAG
                        </button>
                        <button
                          className="chip-button"
                          type="button"
                          onClick={() => onProcessDocument(document.id, "lightrag")}
                        >
                          LightRAG
                        </button>
                        {document.latest_job?.status === "failed" && document.latest_job?.id ? (
                          <button
                            className="chip-button"
                            type="button"
                            onClick={() => onRetryDocument(document.id, document.latest_job.id)}
                          >
                            Retry
                          </button>
                        ) : null}
                        {(document.latest_job?.status === "queued" ||
                          document.latest_job?.status === "processing") &&
                        document.latest_job?.id ? (
                          <button
                            className="chip-button"
                            type="button"
                            onClick={() => onCancelJob(document.latest_job.id)}
                          >
                            Cancel
                          </button>
                        ) : null}
                        <button
                          className="chip-button danger"
                          type="button"
                          onClick={() => onDeleteDocument(document.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-block">
            {documentsLoaded
              ? "No documents match the current filters."
              : "Load the document library to inspect current files."}
          </div>
        )}
      </article>
    </section>
  );
}
