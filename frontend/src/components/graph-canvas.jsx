"use client";

import { formatGraphType } from "../lib/dashboard";

const VIEWBOX_WIDTH = 760;
const VIEWBOX_HEIGHT = 430;

const TYPE_PALETTE = {
  person: { fill: "#ffffff", stroke: "#2368d8", label: "#10326f" },
  people: { fill: "#ffffff", stroke: "#2368d8", label: "#10326f" },
  organization: { fill: "#eef5ff", stroke: "#4e89ea", label: "#17448a" },
  location: { fill: "#f5f9ff", stroke: "#7ba9ff", label: "#2d5a9f" },
  event: { fill: "#eef7ff", stroke: "#5f9cff", label: "#184d95" },
  time: { fill: "#f8fbff", stroke: "#91bcff", label: "#3b5d8f" },
  concept: { fill: "#fdfefe", stroke: "#84a7de", label: "#36527c" },
  entity: { fill: "#ffffff", stroke: "#5f8ed8", label: "#184077" },
  query: { fill: "#eef4ff", stroke: "#1b6fff", label: "#0a3a84" }
};

function getPalette(type) {
  return TYPE_PALETTE[String(type || "").toLowerCase()] || TYPE_PALETTE.entity;
}

function truncate(text, max = 14) {
  const value = String(text || "");
  if (value.length <= max) return value;
  return `${value.slice(0, max - 3)}...`;
}

function buildNeighborMap(edges) {
  const map = new Map();
  edges.forEach((edge) => {
    if (!map.has(edge.source)) map.set(edge.source, new Set());
    if (!map.has(edge.target)) map.set(edge.target, new Set());
    map.get(edge.source).add(edge.target);
    map.get(edge.target).add(edge.source);
  });
  return map;
}

function computeLayout(nodes, edges, focusId) {
  const centerX = VIEWBOX_WIDTH / 2;
  const centerY = VIEWBOX_HEIGHT / 2;
  const positions = new Map();
  const focusNode = nodes.find((node) => node.id === focusId) || nodes[0];

  if (!focusNode) return positions;

  const neighborMap = buildNeighborMap(edges);
  const neighbors = nodes.filter(
    (node) => node.id !== focusNode.id && neighborMap.get(focusNode.id)?.has(node.id)
  );
  const others = nodes.filter(
    (node) => node.id !== focusNode.id && !neighborMap.get(focusNode.id)?.has(node.id)
  );

  positions.set(focusNode.id, { x: centerX, y: centerY });

  neighbors.forEach((node, index) => {
    const angle = -Math.PI / 2 + ((Math.PI * 2) / Math.max(neighbors.length, 1)) * index;
    positions.set(node.id, {
      x: centerX + Math.cos(angle) * 148,
      y: centerY + Math.sin(angle) * 128
    });
  });

  others.forEach((node, index) => {
    const angle = -Math.PI / 2 + ((Math.PI * 2) / Math.max(others.length, 1)) * index;
    const ring = index % 2 === 0 ? 210 : 236;
    positions.set(node.id, {
      x: centerX + Math.cos(angle) * ring,
      y: centerY + Math.sin(angle) * (ring * 0.62)
    });
  });

  return positions;
}

export default function GraphCanvas({
  graph,
  activeNodeId,
  onNodeSelect,
  emptyMessage = "加载图谱后即可查看实体及其关系。"
}) {
  if (!graph?.nodes?.length) {
    return <div className="graph-canvas-empty">{emptyMessage}</div>;
  }

  const nodes = graph.nodes || [];
  const edges = graph.edges || [];
  const focusId =
    activeNodeId ||
    graph.focus_entity_id ||
    nodes.find((node) => node.is_focus)?.id ||
    nodes.find((node) => node.is_primary)?.id ||
    nodes[0]?.id;
  const positions = computeLayout(nodes, edges, focusId);
  const neighborMap = buildNeighborMap(edges);
  const activeNeighbors = neighborMap.get(focusId) || new Set();

  return (
    <div className="graph-canvas-shell">
      <svg className="graph-svg" viewBox={`0 0 ${VIEWBOX_WIDTH} ${VIEWBOX_HEIGHT}`} role="img">
        <defs>
          <linearGradient id="graph-edge-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#5b9df5" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#90caf9" stopOpacity="0.65" />
          </linearGradient>
        </defs>

        {edges.map((edge, index) => {
          const source = positions.get(edge.source);
          const target = positions.get(edge.target);
          if (!source || !target) return null;

          const isActive = edge.source === focusId || edge.target === focusId;
          const midX = (source.x + target.x) / 2;
          const midY = (source.y + target.y) / 2;

          return (
            <g
              key={`${edge.source}-${edge.target}-${index}`}
              className={`graph-edge ${isActive ? "is-active" : ""}`}
            >
              <line x1={source.x} y1={source.y} x2={target.x} y2={target.y} />
              <g className="graph-edge-label">
                <rect x={midX - 44} y={midY - 12} width="88" height="24" rx="12" />
                <text x={midX} y={midY + 4} textAnchor="middle">
                  {truncate(edge.display_label || edge.label || "关联", 12)}
                </text>
              </g>
            </g>
          );
        })}

        {nodes.map((node) => {
          const position = positions.get(node.id);
          if (!position) return null;

          const palette = getPalette(node.type);
          const isFocus = node.id === focusId;
          const isNeighbor = activeNeighbors.has(node.id);
          const isDim = !isFocus && activeNeighbors.size > 0 && !isNeighbor;

          return (
            <g
              key={node.id}
              className={`graph-node ${isFocus ? "is-focus" : ""} ${
                isNeighbor ? "is-neighbor" : ""
              } ${isDim ? "is-dim" : ""}`}
              style={{
                "--node-fill": palette.fill,
                "--node-stroke": palette.stroke,
                "--node-label": palette.label
              }}
              onClick={() => onNodeSelect?.(node.id)}
            >
              <circle cx={position.x} cy={position.y} r={isFocus ? 38 : node.is_primary ? 31 : 27} />
              <text className="graph-node-title" x={position.x} y={position.y - 2} textAnchor="middle">
                {truncate(node.label, isFocus ? 16 : 12)}
              </text>
              <text className="graph-node-meta" x={position.x} y={position.y + 17} textAnchor="middle">
                {truncate(formatGraphType(node.type || "entity"), 10)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
