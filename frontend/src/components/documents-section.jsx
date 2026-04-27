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
  selectionSessionTitle = "\u5f53\u524d\u4f1a\u8bdd",
  onToggleSelectDocument,
  onSelectVisibleReady,
  onClearSelectedDocuments
}) {
  return (
    <section className="page-stack">
      <div className="split-grid">
        <div style={DZ}>
          <div style={dropzoneRow}>
            <p className="eyebrow" style={{ marginBottom: 0 }}>RAG // UPLOAD</p>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("rag")}
              disabled={!adminEnabled}
            >
              UPLOAD
            </button>
          </div>

          <label className="field-block">
            <span>SELECT FILES</span>
            <input
              type="file"
              multiple
              disabled={!adminEnabled}
              onChange={(event) => setRagFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList files={ragFiles} emptyText="NO FILES STAGED FOR RAG PIPELINE." />
        </div>

        <div style={DZ}>
          <div style={dropzoneRow}>
            <p className="eyebrow" style={{ marginBottom: 0 }}>LIGHTRAG // UPLOAD</p>
            <button
              className="button button-primary"
              type="button"
              onClick={() => onUpload("lightrag")}
              disabled={!adminEnabled}
            >
              UPLOAD
            </button>
          </div>

          <label className="field-block">
            <span>SELECT FILES</span>
            <input
              type="file"
              multiple
              disabled={!adminEnabled}
              onChange={(event) => setLightragFiles(Array.from(event.target.files || []))}
            />
          </label>

          <FilePreviewList
            files={lightragFiles}
            emptyText="NO FILES STAGED FOR LIGHTRAG PIPELINE."
          />
        </div>
      </div>

      {!adminEnabled ? (
        <div className="empty-block">
          <span style={{ fontFamily: "var(--font-mono)", textTransform: "uppercase", letterSpacing: "0.08em", fontSize: "var(--text-xs)" }}>
            ADMIN LOGIN REQUIRED FOR UPLOADS AND DOCUMENT MANAGEMENT.
          </span>
        </div>
      ) : null}

      <div style={{ border: "1px solid var(--border-base)", background: "var(--bg-panel)", padding: "16px", display: "grid", gap: "12px" }}>
        <div className="panel-row">
          <p className="eyebrow" style={{ marginBottom: 0 }}>DOCUMENTS // LIBRARY</p>

          <div className="action-row">
            <input
              className="compact-input"
              type="text"
              value={librarySearch}
              onChange={(event) => setLibrarySearch(event.target.value)}
              placeholder="FILTER BY NAME, TYPE, PARSER, MODE..."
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
              {documentsBusy ? "REFRESHING..." : "REFRESH"}
            </button>
          </div>
        </div>

        {selectionEnabled ? (
          <div className="selection-toolbar">
            <div className="selection-summary">
              <strong>{selectionSessionTitle}</strong>
              <span>SELECTED {selectedDocumentIds.length} READY DOCUMENTS</span>
            </div>
            <div className="action-row">
              <button className="button button-secondary" type="button" onClick={onSelectVisibleReady}>
                SELECT VISIBLE READY
              </button>
              <button className="button button-secondary" type="button" onClick={onClearSelectedDocuments}>
                CLEAR SELECTION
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
                  {selectionEnabled ? <th>SESS</th> : null}
                  <th>DOCUMENT</th>
                  <th>STATUS</th>
                  <th>MODE</th>
                  <th>PROGRESS</th>
                  <th>UPDATED</th>
                  <th>ACTIONS</th>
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
                            RETRY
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
                            CANCEL
                          </button>
                        ) : null}
                        <button
                          className="chip-button danger"
                          type="button"
                          onClick={() => onDeleteDocument(document.id)}
                          disabled={!adminEnabled}
                        >
                          DELETE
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
              ? "NO DOCUMENTS MATCH CURRENT FILTERS."
              : "LOAD DOCUMENT LIBRARY TO VIEW FILES."}
          </div>
        )}
      </div>
    </section>
  );
}
