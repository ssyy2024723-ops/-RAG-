"use client";

import { formatDateTime } from "../lib/dashboard";

export function MetricCard({ label, value, detail = "" }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
      {detail ? <small>{detail}</small> : null}
    </div>
  );
}

export function StatusPill({ tone = "neutral", children }) {
  return <span className={`status-pill is-${tone}`}>{children}</span>;
}

export function FeedbackBanner({ notice, compact = false }) {
  if (!notice?.message) return null;
  return (
    <div className={`feedback-banner is-${notice.tone} ${compact ? "is-compact" : ""}`}>
      {notice.message}
    </div>
  );
}

export function FilePreviewList({ files = [], emptyText }) {
  return (
    <div className="file-preview-list">
      {files.length ? (
        files.map((file) => (
          <div key={`${file.name}-${file.lastModified}`} className="file-preview-item">
            <strong>{file.name}</strong>
            <span>{Math.max(file.size / 1024, 1).toFixed(1)} KB</span>
          </div>
        ))
      ) : (
        <div className="empty-inline">{emptyText}</div>
      )}
    </div>
  );
}

export function MessageCard({ message, onOpenSource }) {
  const roleLabel = message.role === "user" ? "用户" : "助手";

  return (
    <article
      className={`message-card is-${message.role} ${message.error ? "is-error" : ""} ${
        message.pending ? "is-pending" : ""
      }`}
    >
      <div className="message-head">
        <div className="message-role">
          <strong>{roleLabel}</strong>
          {message.pending ? <StatusPill tone="info">思考中</StatusPill> : null}
          {message.error ? <StatusPill tone="error">错误</StatusPill> : null}
        </div>
        <span>{formatDateTime(message.createdAt)}</span>
      </div>

      <div className="message-body">{message.content || "暂无内容。"}</div>

      {!!message.sources?.length && (
        <div className="source-list">
          {message.sources.map((source, index) => (
            <button
              key={`${source.id || index}-${index}`}
              type="button"
              className="source-chip"
              onClick={() => onOpenSource?.(source)}
            >
              <span>{source.document || "来源"}</span>
              <small>相关度 {Number(source.score || 0).toFixed(3)}</small>
            </button>
          ))}
        </div>
      )}
    </article>
  );
}

export function FieldBlock({ label, children, hint = "" }) {
  return (
    <label className="field-block">
      <span>{label}</span>
      {children}
      {hint ? <small>{hint}</small> : null}
    </label>
  );
}

export function CheckBlock({ label, checked, onChange, hint = "", disabled = false }) {
  return (
    <label className="check-block">
      <input type="checkbox" checked={checked} onChange={onChange} disabled={disabled} />
      <span>{label}</span>
      {hint ? <small>{hint}</small> : null}
    </label>
  );
}

export function ModalShell({ open, title, onClose, children, wide = false }) {
  if (!open) return null;

  return (
    <div className="modal-shell" onClick={onClose}>
      <div
        className={`modal-card ${wide ? "is-wide" : ""}`}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="panel-row">
          <div>
            <p className="eyebrow">弹窗</p>
            <h3>{title}</h3>
          </div>
          <button className="button button-secondary" type="button" onClick={onClose}>
            关闭
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function DrawerShell({
  open,
  title,
  onClose,
  children,
  side = "right",
  width = "medium"
}) {
  if (!open) return null;

  return (
    <div className="drawer-shell">
      <button className="drawer-backdrop" type="button" aria-label="关闭抽屉" onClick={onClose} />
      <aside className={`drawer-panel is-${side} is-${width}`}>
        <div className="drawer-header">
          <div>
            <p className="eyebrow">抽屉</p>
            <h3>{title}</h3>
          </div>
          <button className="button button-secondary" type="button" onClick={onClose}>
            关闭
          </button>
        </div>
        <div className="drawer-body">{children}</div>
      </aside>
    </div>
  );
}
