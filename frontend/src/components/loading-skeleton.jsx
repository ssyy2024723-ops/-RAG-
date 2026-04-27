"use client";

export function SkeletonBlock({ height = "24px", width = "100%", style }) {
  return (
    <div
      className="skeleton-pulse"
      style={{
        height,
        width,
        borderRadius: 12,
        background: "rgba(100, 181, 246, 0.1)",
        animation: "skeleton-pulse 1.8s ease-in-out infinite",
        ...style,
      }}
    />
  );
}

export function SkeletonCard({ lines = 3 }) {
  return (
    <div className="panel-card" style={{ display: "grid", gap: 14 }}>
      <SkeletonBlock height="20px" width="60%" />
      {Array.from({ length: lines }).map((_, i) => (
        <SkeletonBlock key={i} height="16px" width={`${80 - i * 10}%`} />
      ))}
    </div>
  );
}

export function SkeletonTable({ rows = 5, cols = 4 }) {
  return (
    <div className="table-shell">
      <table className="data-table" style={{ width: "100%" }}>
        <thead>
          <tr>
            {Array.from({ length: cols }).map((_, i) => (
              <th key={i}>
                <SkeletonBlock height="16px" width="80px" />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }).map((_, row) => (
            <tr key={row}>
              {Array.from({ length: cols }).map((_, col) => (
                <td key={col}>
                  <SkeletonBlock height="16px" />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SkeletonChat({ messages = 3 }) {
  return (
    <div className="chat-thread" style={{ display: "grid", gap: 14 }}>
      {Array.from({ length: messages }).map((_, i) => (
        <div key={i} className="message-card" style={{ display: "grid", gap: 10, padding: 14 }}>
          <SkeletonBlock height="14px" width="80px" />
          <SkeletonBlock height="16px" width={`${60 + i * 15}%`} />
          <SkeletonBlock height="16px" width={`${40 + i * 10}%`} />
        </div>
      ))}
    </div>
  );
}
