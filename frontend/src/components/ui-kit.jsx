"use client";

import { formatDateTime } from "../lib/dashboard";
import styles from "../styles/ui-kit.module.css";

export function MetricCard({ label, value, detail = "" }) {
  return (
    <div className={styles.metricCard}>
      <span className={styles.metricLabel}>{label}</span>
      <strong className={styles.metricValue}>{value}</strong>
      {detail ? <small className={styles.metricDetail}>{detail}</small> : null}
      <div className={styles.metricCardDeco}></div>
    </div>
  );
}

export function StatusPill({ tone = "neutral", children }) {
  return (
    <span className={`${styles.statusPill} ${styles[`tone-${tone}`]}`}>
      {children}
    </span>
  );
}

export function FeedbackBanner({ notice, compact = false }) {
  if (!notice?.message) return null;
  return (
    <div className={`${styles.feedbackBanner} ${styles[`tone-${notice.tone}`]} ${compact ? styles.compact : ""}`}>
      <span>{notice.message}</span>
    </div>
  );
}

export function FilePreviewList({ files = [], emptyText }) {
  return (
    <div className={styles.filePreviewList}>
      {files.length ? (
        files.map((file) => (
          <div key={`${file.name}-${file.lastModified}`} className={styles.filePreviewItem}>
            <div className={styles.fileIcon}></div>
            <div className={styles.fileInfo}>
              <strong className={styles.fileName}>{file.name}</strong>
              <span className={styles.fileSize}>{Math.max(file.size / 1024, 1).toFixed(1)} KB</span>
            </div>
          </div>
        ))
      ) : (
        <div className={styles.emptyInline}>{emptyText}</div>
      )}
    </div>
  );
}

export function MessageCard({ message, onOpenSource }) {
  const roleLabel = message.role === "user" ? "> 用户" : "> 系统";
  const isUser = message.role === "user";

  return (
    <article
      className={`${styles.messageCard} ${isUser ? styles.isUser : styles.isSystem} ${
        message.error ? styles.isError : ""
      } ${message.pending ? styles.isPending : ""}`}
    >
      <div className={styles.messageHead}>
        <div className={styles.messageRole}>
          <div className={styles.roleIndicator}></div>
          <strong>{roleLabel}</strong>
          {message.pending ? <StatusPill tone="info">思考中</StatusPill> : null}
          {message.error ? <StatusPill tone="error">错误</StatusPill> : null}
        </div>
        <span className={styles.messageTime}>{formatDateTime(message.createdAt)}</span>
      </div>

      <div className={styles.messageBody}>{message.content || "-- 空 --"}</div>

      {!!message.sources?.length && (
        <div className={styles.sourceList}>
          <div className={styles.sourceLabel}>来源_</div>
          <div className={styles.sourceItems}>
            {message.sources.map((source, index) => (
              <button
                key={`${source.id || index}-${index}`}
                type="button"
                className={styles.sourceChip}
                onClick={() => onOpenSource?.(source)}
              >
                <span className={styles.sourceName}>{source.document || "未知"}</span>
                <small className={styles.sourceScore}>相关度: {Number(source.score || 0).toFixed(3)}</small>
              </button>
            ))}
          </div>
        </div>
      )}
    </article>
  );
}

export function FieldBlock({ label, children, hint = "" }) {
  return (
    <label className={styles.fieldBlock}>
      <span className={styles.fieldLabel}>{label}</span>
      <div className={styles.fieldInputWrapper}>
        {children}
      </div>
      {hint ? <small className={styles.fieldHint}>{hint}</small> : null}
    </label>
  );
}

export function CheckBlock({ label, checked, onChange, hint = "", disabled = false }) {
  return (
    <label className={`${styles.checkBlock} ${disabled ? styles.disabled : ""}`}>
      <div className={styles.checkboxWrapper}>
        <input type="checkbox" checked={checked} onChange={onChange} disabled={disabled} className={styles.checkboxInput} />
        <div className={styles.checkboxCustom}></div>
      </div>
      <div className={styles.checkContent}>
        <span className={styles.checkLabel}>{label}</span>
        {hint ? <small className={styles.checkHint}>{hint}</small> : null}
      </div>
    </label>
  );
}

export function ModalShell({ open, title, onClose, children, wide = false, maxWidth = undefined }) {
  if (!open) return null;

  return (
    <div className={styles.modalShell} onClick={onClose}>
      <div
        className={`${styles.modalCard} ${wide ? styles.isWide : ""} ${maxWidth ? styles.hasMaxWidth : ""}`}
        style={maxWidth ? { maxWidth } : undefined}
        onClick={(event) => event.stopPropagation()}
      >
        <div className={styles.modalHeader}>
          <div>
            <p className={styles.eyebrow}>弹窗 // 覆盖层</p>
            <h3 className={styles.modalTitle}>{title}</h3>
          </div>
          <button className={styles.closeButton} type="button" onClick={onClose}>
            [ 关闭 ]
          </button>
        </div>
        <div className={styles.modalBody}>
          {children}
        </div>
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
    <div className={styles.drawerShell}>
      <button className={styles.drawerBackdrop} type="button" aria-label="关闭" onClick={onClose} />
      <aside className={`${styles.drawerPanel} ${styles[`side-${side}`]} ${styles[`width-${width}`]}`}>
        <div className={styles.drawerHeader}>
          <div>
            <p className={styles.eyebrow}>抽屉 // 覆盖层</p>
            <h3 className={styles.drawerTitle}>{title}</h3>
          </div>
          <button className={styles.closeButton} type="button" onClick={onClose}>
            [ 关闭 ]
          </button>
        </div>
        <div className={styles.drawerBody}>{children}</div>
      </aside>
    </div>
  );
}
