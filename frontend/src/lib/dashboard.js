"use client";

export const STORAGE_KEYS = {
  settings: "ekg-react-settings",
  sessions: "ekg-react-sessions",
  auth: "ekg-react-auth"
};

export const DEFAULT_SETTINGS = {
  apiBase: process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000/api/v1",
  llmModel: "anthropic/claude-opus-4-7",
  llmApiBase: "",
  llmApiKey: "",
  embeddingModel: "BAAI/bge-m3",
  embeddingApiBase: "",
  embeddingApiKey: "",
  rerankModel: "Qwen/Qwen3-Reranker-8B",
  rerankApiBase: "",
  rerankApiKey: "",
  parser: "docling",
  retrievalDocumentCount: 10,
  topKChunks: 5,
  rerankTopN: 20,
  useRerank: true,
  includeSources: true,
  retrievalMode: "hybrid",
  lightragQueryMode: "hybrid",
  chunkSize: 500,
  chunkOverlap: 80,
  chunkUnit: "characters",
  embeddingDimension: "auto",
  processingTimeoutSeconds: 600,
  lightragLlmMaxAsync: 8,
  lightragEmbeddingBatchNum: 64,
  embeddingBatchSize: 64,
  graphNodeLimit: 12,
  graphFocusDepth: 1
};

export const EMPTY_AUTH = {
  accessToken: "",
  expiresAt: "",
  user: null
};

const SENSITIVE_LOCAL_SETTING_FIELDS = ["llmApiKey", "embeddingApiKey", "rerankApiKey"];

export const NAV_ITEMS = [
  { id: "workspace", href: "/", label: "工作台", kicker: "问答与图谱联动" },
  { id: "documents", href: "/documents", label: "文档库", kicker: "上传与处理" },
  { id: "settings", href: "/settings", label: "运行设置", kicker: "模型与参数控制" }
];

export const SECTION_COPY = {
  workspace: {
    title: "知识工作台",
    summary: "选择可用文档后发起问答，并从回答结果快速切换到当前上下文对应的知识图谱。"
  },
  documents: {
    title: "文档库",
    summary: "统一上传文件、启动 RAG 或 LightRAG 处理任务，并在一个表格里查看全部文档状态。"
  },
  settings: {
    title: "运行设置",
    summary: "在本地调整模型、检索和图谱参数，确认无误后再同步到后端环境。"
  }
};

export const PARSER_OPTIONS = [
  { value: "docling", label: "Docling" },
  { value: "azure-di", label: "Azure Document Intelligence" },
  { value: "adobe-pdf", label: "Adobe PDF Extract" },
  { value: "basic", label: "基础加载器" }
];

export const RETRIEVAL_OPTIONS = [
  { value: "hybrid", label: "混合检索" },
  { value: "vector", label: "向量检索" },
  { value: "keyword", label: "关键词检索" },
  { value: "lightrag", label: "LightRAG" }
];

export const LIGHTRAG_QUERY_OPTIONS = [
  { value: "local", label: "局部" },
  { value: "global", label: "全局" },
  { value: "hybrid", label: "混合" },
  { value: "naive", label: "朴素" },
  { value: "mix", label: "混合增强" },
  { value: "bypass", label: "直通" }
];

export const STATUS_LABELS = {
  ready: "已就绪",
  uploaded: "已上传",
  queued: "排队中",
  processing: "处理中",
  failed: "失败",
  cancelled: "已取消"
};

export const STATUS_FILTER_OPTIONS = [
  { value: "all", label: "全部状态" },
  { value: "ready", label: STATUS_LABELS.ready },
  { value: "uploaded", label: STATUS_LABELS.uploaded },
  { value: "queued", label: STATUS_LABELS.queued },
  { value: "processing", label: STATUS_LABELS.processing },
  { value: "failed", label: STATUS_LABELS.failed },
  { value: "cancelled", label: STATUS_LABELS.cancelled }
];

const GRAPH_TYPE_LABELS = {
  person: "人物",
  people: "人物",
  organization: "组织",
  location: "地点",
  event: "事件",
  time: "时间",
  concept: "概念",
  entity: "实体",
  query: "查询"
};

const INDEXING_MODE_LABELS = {
  rag: "RAG",
  lightrag: "LightRAG"
};

const ROLE_LABELS = {
  admin: "管理员"
};

export const STATUS_TONES = {
  ready: "success",
  uploaded: "warning",
  queued: "info",
  processing: "info",
  failed: "error",
  cancelled: "warning",
  default: "neutral"
};

export function createNotice(message = "", tone = "neutral") {
  return { message, tone };
}

export function createId(prefix = "id") {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function createSession(index = 1) {
  return {
    id: createId("session"),
    title: `会话 ${index}`,
    createdAt: new Date().toISOString(),
    selectedDocumentIds: [],
    messages: []
  };
}

export function normalizeText(value) {
  return String(value ?? "").trim();
}

function firstDefined(...values) {
  return values.find((value) => value !== undefined && value !== null);
}

function clampNumber(value, min, max, fallback) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return fallback;
  return Math.min(max, Math.max(min, Math.round(numeric)));
}

function normalizeBoolean(value, fallback) {
  if (typeof value === "boolean") return value;
  if (value === "true") return true;
  if (value === "false") return false;
  return fallback;
}

export function normalizeSettings(value = {}) {
  return {
    apiBase: normalizeText(value.apiBase ?? value.api_base) ?? DEFAULT_SETTINGS.apiBase,
    llmModel: normalizeText(value.llmModel ?? value.llm_model) ?? DEFAULT_SETTINGS.llmModel,
    llmApiBase: normalizeText(value.llmApiBase ?? value.llm_api_base),
    llmApiKey: normalizeText(value.llmApiKey ?? value.llm_api_key),
    embeddingModel:
      normalizeText(value.embeddingModel ?? value.embedding_model) ?? DEFAULT_SETTINGS.embeddingModel,
    embeddingApiBase: normalizeText(value.embeddingApiBase ?? value.embedding_api_base),
    embeddingApiKey: normalizeText(value.embeddingApiKey ?? value.embedding_api_key),
    rerankModel:
      normalizeText(value.rerankModel ?? value.rerank_model) ?? DEFAULT_SETTINGS.rerankModel,
    rerankApiBase: normalizeText(value.rerankApiBase ?? value.rerank_api_base),
    rerankApiKey: normalizeText(value.rerankApiKey ?? value.rerank_api_key),
    parser: normalizeText(value.parser) ?? DEFAULT_SETTINGS.parser,
    retrievalDocumentCount: clampNumber(
      value.retrievalDocumentCount ?? value.retrieval_document_count,
      1,
      100,
      DEFAULT_SETTINGS.retrievalDocumentCount
    ),
    topKChunks: clampNumber(
      value.topKChunks ?? value.top_k_chunks ?? value.top_k,
      1,
      20,
      DEFAULT_SETTINGS.topKChunks
    ),
    rerankTopN: clampNumber(
      value.rerankTopN ?? value.rerank_top_n,
      1,
      100,
      DEFAULT_SETTINGS.rerankTopN
    ),
    useRerank: normalizeBoolean(value.useRerank ?? value.use_rerank, DEFAULT_SETTINGS.useRerank),
    includeSources: normalizeBoolean(
      value.includeSources ?? value.include_sources,
      DEFAULT_SETTINGS.includeSources
    ),
    retrievalMode:
      normalizeText(value.retrievalMode ?? value.retrieval_mode) ??
      DEFAULT_SETTINGS.retrievalMode,
    lightragQueryMode:
      normalizeText(value.lightragQueryMode ?? value.lightrag_query_mode) ??
      DEFAULT_SETTINGS.lightragQueryMode,
    chunkSize: clampNumber(value.chunkSize ?? value.chunk_size, 100, 4000, DEFAULT_SETTINGS.chunkSize),
    chunkOverlap: clampNumber(
      value.chunkOverlap ?? value.chunk_overlap,
      0,
      2000,
      DEFAULT_SETTINGS.chunkOverlap
    ),
    chunkUnit:
      normalizeText(value.chunkUnit ?? value.chunk_unit) ?? DEFAULT_SETTINGS.chunkUnit,
    embeddingDimension:
      normalizeText(value.embeddingDimension ?? value.embedding_dimension) ??
      DEFAULT_SETTINGS.embeddingDimension,
    processingTimeoutSeconds: clampNumber(
      value.processingTimeoutSeconds ?? value.processing_timeout_seconds,
      60,
      7200,
      DEFAULT_SETTINGS.processingTimeoutSeconds
    ),
    lightragLlmMaxAsync: clampNumber(
      value.lightragLlmMaxAsync ?? value.lightrag_llm_max_async,
      1,
      32,
      DEFAULT_SETTINGS.lightragLlmMaxAsync
    ),
    lightragEmbeddingBatchNum: clampNumber(
      value.lightragEmbeddingBatchNum ?? value.lightrag_embedding_batch_num,
      1,
      256,
      DEFAULT_SETTINGS.lightragEmbeddingBatchNum
    ),
    embeddingBatchSize: clampNumber(
      value.embeddingBatchSize ?? value.embedding_batch_size,
      1,
      256,
      DEFAULT_SETTINGS.embeddingBatchSize
    ),
    graphNodeLimit: clampNumber(
      value.graphNodeLimit ?? value.graph_node_limit,
      4,
      40,
      DEFAULT_SETTINGS.graphNodeLimit
    ),
    graphFocusDepth: clampNumber(
      value.graphFocusDepth ?? value.graph_focus_depth,
      1,
      2,
      DEFAULT_SETTINGS.graphFocusDepth
    )
  };
}

export function normalizeAuthState(value = {}) {
  const accessToken = normalizeText(value.accessToken || value.access_token);
  const expiresAt = normalizeText(value.expiresAt || value.expires_at);
  const user =
    value?.user && typeof value.user === "object"
      ? {
          id: normalizeText(value.user.id),
          username: normalizeText(value.user.username),
          role: normalizeText(value.user.role || "admin") || "admin"
        }
      : null;

  return { accessToken, expiresAt, user };
}

export function sanitizeSettingsForStorage(value = {}) {
  const sanitized = { ...normalizeSettings(value) };
  for (const field of SENSITIVE_LOCAL_SETTING_FIELDS) {
    sanitized[field] = "";
  }
  return sanitized;
}

function normalizeMessage(value) {
  if (!value || typeof value !== "object") return null;
  return {
    id: normalizeText(value.id) || createId("message"),
    role: normalizeText(value.role) || "assistant",
    content: String(value.content ?? ""),
    createdAt: normalizeText(value.createdAt || value.created_at) || new Date().toISOString(),
    sources: Array.isArray(value.sources) ? value.sources : [],
    appliedSettings: value.appliedSettings || value.applied_settings || null,
    pending: !!value.pending,
    error: !!value.error,
    focusEntityId: normalizeText(value.focusEntityId || value.focus_entity_id),
    focusEntityLabel: normalizeText(value.focusEntityLabel || value.focus_entity_label),
    focusDocumentId: normalizeText(value.focusDocumentId || value.focus_document_id)
  };
}

function normalizeSession(value, index = 1) {
  if (!value || typeof value !== "object") return null;
  const selectedDocumentIds = value.selectedDocumentIds || value.selected_document_ids;
  return {
    id: normalizeText(value.id) || createId("session"),
    title: normalizeText(value.title) || `会话 ${index}`,
    createdAt: normalizeText(value.createdAt || value.created_at) || new Date().toISOString(),
    selectedDocumentIds: Array.isArray(selectedDocumentIds)
      ? selectedDocumentIds.map((item) => normalizeText(item)).filter(Boolean)
      : [],
    messages: Array.isArray(value.messages)
      ? value.messages.map((item) => normalizeMessage(item)).filter(Boolean)
      : []
  };
}

export function normalizeSessionBundle(value) {
  if (Array.isArray(value)) {
    const sessions = value.map((item, index) => normalizeSession(item, index + 1)).filter(Boolean);
    return { activeSessionId: sessions[0]?.id || "", sessions };
  }

  const sessions = Array.isArray(value?.sessions)
    ? value.sessions.map((item, index) => normalizeSession(item, index + 1)).filter(Boolean)
    : [];

  return {
    activeSessionId: normalizeText(value?.activeSessionId || value?.active_session_id),
    sessions
  };
}

export function readStoredJson(key, fallback) {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

export function writeStoredJson(key, value) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(key, JSON.stringify(value));
}

export function removeStoredJson(key) {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(key);
}

export function formatDateTime(value) {
  const source = normalizeText(value);
  if (!source) return "-";
  const date = new Date(source);
  if (Number.isNaN(date.getTime())) return source;
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  });
}

export function formatShortDate(value) {
  const source = normalizeText(value);
  if (!source) return "-";
  const date = new Date(source);
  if (Number.isNaN(date.getTime())) return source;
  return date.toLocaleString("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit"
  });
}

export function isAuthenticated(auth) {
  return !!auth?.accessToken && !!auth?.user;
}

export function isAdmin(auth) {
  return !!auth?.accessToken && auth?.user?.role === "admin";
}

export function optionalAuthHeaders(auth) {
  return auth?.accessToken ? { Authorization: `Bearer ${auth.accessToken}` } : {};
}

export function parseJsonResponse(response) {
  return response.text().then((text) => {
    if (!text) return null;
    try {
      return JSON.parse(text);
    } catch {
      return text;
    }
  });
}

export function extractApiError(data, status) {
  if (typeof data === "string" && data.trim()) return data.trim();
  const detail = data?.detail;
  const detailMsg = detail && typeof detail === "object"
    ? (normalizeText(detail.message) || normalizeText(detail.code))
    : normalizeText(detail);
  const message =
    normalizeText(data?.message) ||
    detailMsg ||
    normalizeText(data?.error) ||
    normalizeText(data?.code);
  return message || `请求失败（${status}）`;
}

function normalizeStatus(value) {
  return normalizeText(value).toLowerCase() || "uploaded";
}

function defaultProgress(status) {
  if (status === "ready") return 100;
  if (status === "processing") return 5;
  return 0;
}

function defaultProgressMessage(status) {
  if (status === "queued") return "任务已进入队列，等待处理。";
  if (status === "processing") return "正在准备文档处理。";
  if (status === "ready") return "处理完成。";
  if (status === "failed") return "处理失败。";
  if (status === "cancelled") return "处理已取消。";
  return "文件已上传，等待开始。";
}

function normalizeJob(job) {
  if (!job || typeof job !== "object") return null;
  const status = normalizeStatus(job.status);
  return {
    ...job,
    id: normalizeText(job.id),
    document_id: normalizeText(job.document_id),
    job_type: normalizeText(job.job_type),
    status,
    progress_percent: clampNumber(job.progress_percent, 0, 100, defaultProgress(status)),
    progress_message: normalizeText(job.progress_message) || defaultProgressMessage(status),
    error_message: normalizeText(job.error_message),
    started_at: normalizeText(job.started_at),
    finished_at: normalizeText(job.finished_at),
    created_at: normalizeText(job.created_at)
  };
}

export function normalizeDocument(document) {
  if (!document || typeof document !== "object") return null;
  const { collection: legacyCollection, ...rest } = document;
  void legacyCollection;
  const latestJob = normalizeJob(document.latest_job || document.latestJob);
  const status = normalizeStatus(document.status || latestJob?.status || "uploaded");

  return {
    ...rest,
    id: normalizeText(document.id),
    name:
      normalizeText(document.name) ||
      normalizeText(document.original_filename) ||
      "未命名文档",
    original_filename: normalizeText(document.original_filename),
    file_type: normalizeText(document.file_type || document.fileType) || "file",
    status,
    current_indexing_type: normalizeText(
      document.current_indexing_type || document.currentIndexingType
    ),
    parser: normalizeText(document.parser) || DEFAULT_SETTINGS.parser,
    document_type_id: normalizeText(document.document_type_id),
    document_type: document.document_type && typeof document.document_type === "object"
      ? {
          id: normalizeText(document.document_type.id),
          name: normalizeText(document.document_type.name),
          description: normalizeText(document.document_type.description),
        }
      : null,
    created_at: normalizeText(document.created_at),
    updated_at: normalizeText(document.updated_at || document.created_at),
    progress_percent: clampNumber(
      firstDefined(document.progress_percent, latestJob?.progress_percent),
      0,
      100,
      defaultProgress(status)
    ),
    progress_message:
      normalizeText(
        firstDefined(
          document.progress_message,
          latestJob?.progress_message,
          latestJob?.error_message,
          document.failure_reason
        )
      ) || defaultProgressMessage(status),
    latest_job: latestJob,
    failure_reason: normalizeText(document.failure_reason || latestJob?.error_message)
  };
}

export function extractDocumentItems(data) {
  if (Array.isArray(data)) return data.map((item) => normalizeDocument(item)).filter(Boolean);
  if (Array.isArray(data?.items)) return data.items.map((item) => normalizeDocument(item)).filter(Boolean);
  if (data && typeof data === "object" && data.id) {
    const single = normalizeDocument(data);
    return single ? [single] : [];
  }
  return [];
}

export function sortDocuments(left, right) {
  return (
    new Date(right.updated_at || right.created_at).getTime() -
    new Date(left.updated_at || left.created_at).getTime()
  );
}

export function getDocumentStatus(document) {
  const latestStatus = normalizeStatus(document?.latest_job?.status);
  if (latestStatus && latestStatus !== "ready" && latestStatus !== "uploaded") return latestStatus;
  return normalizeStatus(document?.status || latestStatus || "uploaded");
}

export function getDocumentStatusText(document) {
  return STATUS_LABELS[getDocumentStatus(document)] || STATUS_LABELS.uploaded;
}

export function getStatusLabel(status) {
  return STATUS_LABELS[normalizeStatus(status)] || STATUS_LABELS.uploaded;
}

export function getStatusTone(status) {
  return STATUS_TONES[status] || STATUS_TONES.default;
}

export function getDocumentProgress(document) {
  const status = getDocumentStatus(document);
  return clampNumber(
    firstDefined(document?.latest_job?.progress_percent, document?.progress_percent),
    0,
    100,
    defaultProgress(status)
  );
}

export function getDocumentProgressMessage(document) {
  const status = getDocumentStatus(document);
  return (
    normalizeText(
      firstDefined(
        document?.latest_job?.progress_message,
        document?.progress_message,
        document?.latest_job?.error_message,
        document?.failure_reason
      )
    ) || defaultProgressMessage(status)
  );
}

export function normalizeGraphData(data = {}) {
  return {
    nodes: Array.isArray(data.nodes)
      ? data.nodes
          .map((node) => ({
            ...node,
            id: normalizeText(node.id),
            label: normalizeText(node.label || node.name) || "未命名实体",
            type: normalizeText(node.type || "entity").toLowerCase() || "entity",
            document_id: normalizeText(node.document_id),
            description: normalizeText(node.description),
            aliases: Array.isArray(node.aliases)
              ? node.aliases.map((item) => normalizeText(item)).filter(Boolean)
              : [],
            mention_count: clampNumber(node.mention_count, 0, 999999, 0),
            chunk_count: clampNumber(node.chunk_count, 0, 999999, 0),
            chapter_coverage: Number(node.chapter_coverage || 0),
            score: Number(node.score || 0),
            is_primary: !!node.is_primary,
            is_focus: !!node.is_focus
          }))
          .filter((node) => node.id)
      : [],
    edges: Array.isArray(data.edges)
      ? data.edges
          .map((edge) => ({
            ...edge,
            source: normalizeText(edge.source),
            target: normalizeText(edge.target),
            label: normalizeText(edge.label) || "关联",
            display_label: normalizeText(edge.display_label),
            description: normalizeText(edge.description),
            evidence: normalizeText(edge.evidence),
            evidence_count: clampNumber(edge.evidence_count, 0, 999999, 0),
            score: Number(edge.score || 0)
          }))
          .filter((edge) => edge.source && edge.target)
      : [],
    document_id: normalizeText(data.document_id),
    focus_entity_id: normalizeText(data.focus_entity_id),
    focus_entity_label: normalizeText(data.focus_entity_label),
    graph_depth: clampNumber(data.graph_depth, 1, 2, 1),
    node_limit: clampNumber(data.node_limit, 4, 40, DEFAULT_SETTINGS.graphNodeLimit)
  };
}

export function filterDocuments(documents, search, statusFilter = "all") {
  const query = normalizeText(search).toLowerCase();
  return documents.filter((document) => {
    const status = getDocumentStatus(document);
    const matchesStatus = statusFilter === "all" || status === statusFilter;
    const haystack = [
      document.name,
      document.original_filename,
      document.file_type,
      document.current_indexing_type,
      document.parser,
      document.document_type?.name,
    ]
      .join(" ")
      .toLowerCase();
    return matchesStatus && (!query || haystack.includes(query));
  });
}

export function buildRemoteSettingsPayload(settings) {
  return {
    llm_model: settings.llmModel,
    llm_api_base: settings.llmApiBase,
    llm_api_key: settings.llmApiKey || null,
    embedding_model: settings.embeddingModel,
    embedding_api_base: settings.embeddingApiBase,
    embedding_api_key: settings.embeddingApiKey || null,
    rerank_model: settings.rerankModel,
    rerank_api_base: settings.rerankApiBase,
    rerank_api_key: settings.rerankApiKey || null,
    parser: settings.parser,
    retrieval_document_count: settings.retrievalDocumentCount,
    top_k_chunks: settings.topKChunks,
    rerank_top_n: Math.max(settings.topKChunks, settings.rerankTopN),
    use_rerank: !!settings.useRerank,
    include_sources: !!settings.includeSources,
    retrieval_mode: settings.retrievalMode,
    lightrag_query_mode: settings.lightragQueryMode,
    chunk_size: settings.chunkSize,
    chunk_overlap: Math.min(settings.chunkOverlap, Math.max(settings.chunkSize - 1, 0)),
    chunk_unit: settings.chunkUnit,
    embedding_dimension: normalizeText(settings.embeddingDimension) || "auto",
    processing_timeout_seconds: settings.processingTimeoutSeconds,
    lightrag_llm_max_async: settings.lightragLlmMaxAsync,
    lightrag_embedding_batch_num: settings.lightragEmbeddingBatchNum,
    embedding_batch_size: settings.embeddingBatchSize,
    graph_node_limit: settings.graphNodeLimit,
    graph_focus_depth: settings.graphFocusDepth
  };
}

export function buildChatPayload({ question, settings, session }) {
  return {
    question,
    session_id: session?.id || null,
    parser: settings.parser,
    model: settings.llmModel,
    embedding_model: settings.embeddingModel,
    rerank_model: settings.rerankModel,
    retrieval_document_count: settings.retrievalDocumentCount,
    top_k_chunks: settings.topKChunks,
    rerank_top_n: Math.max(settings.topKChunks, settings.rerankTopN),
    use_rerank: !!settings.useRerank,
    include_sources: !!settings.includeSources,
    retrieval_mode: settings.retrievalMode,
    lightrag_query_mode: settings.lightragQueryMode,
    graph_node_limit: settings.graphNodeLimit,
    graph_focus_depth: settings.graphFocusDepth,
    selected_documents: session?.selectedDocumentIds || []
  };
}

export function downloadJson(filename, data) {
  if (typeof window === "undefined") return;
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: "application/json;charset=utf-8"
  });
  const url = window.URL.createObjectURL(blob);
  const anchor = window.document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  window.document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

export function summarizeRole(auth) {
  if (!isAuthenticated(auth))   return "访客";
  if (auth.user?.role === "admin") return ROLE_LABELS.admin;
  return ROLE_LABELS[auth.user?.role] || auth.user?.role || "Guest";
}

export function formatGraphType(type) {
  const normalized = normalizeText(type).toLowerCase();
  return GRAPH_TYPE_LABELS[normalized] || normalizeText(type) || GRAPH_TYPE_LABELS.entity;
}

export function formatIndexingMode(mode) {
  const normalized = normalizeText(mode).toLowerCase();
  if (!normalized) return "-";
  return INDEXING_MODE_LABELS[normalized] || normalizeText(mode);
}

export function formatRetrievalMode(mode) {
  const normalized = normalizeText(mode).toLowerCase();
  const matched = RETRIEVAL_OPTIONS.find((option) => option.value === normalized);
  return matched?.label || normalizeText(mode) || "-";
}
