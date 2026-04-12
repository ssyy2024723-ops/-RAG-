"use client";

import Link from "next/link";
import { startTransition, useDeferredValue, useEffect, useState } from "react";
import DocumentsSection from "./documents-section";
import SettingsSection from "./settings-section";
import WorkspaceSection from "./workspace-section";
import { FeedbackBanner, MetricCard, ModalShell, StatusPill } from "./ui-kit";
import {
  buildChatPayload,
  buildRemoteSettingsPayload,
  createId,
  createNotice,
  createSession,
  DEFAULT_DEBUG,
  DEFAULT_SETTINGS,
  EMPTY_AUTH,
  extractApiError,
  extractDocumentItems,
  filterDocuments,
  formatDateTime,
  formatIndexingMode,
  formatRetrievalMode,
  formatShortDate,
  getDocumentStatus,
  getStatusLabel,
  getStatusTone,
  isAdmin,
  NAV_ITEMS,
  normalizeAuthState,
  normalizeDebugSettings,
  normalizeGraphData,
  normalizeSettings,
  normalizeSessionBundle,
  normalizeText,
  optionalAuthHeaders,
  parseJsonResponse,
  readStoredJson,
  SECTION_COPY,
  STORAGE_KEYS,
  STATUS_FILTER_OPTIONS,
  summarizeRole,
  writeStoredJson,
  sortDocuments,
  downloadJson
} from "../lib/dashboard";

const BOOTSTRAP_SESSION = {
  id: "session-bootstrap",
  title: "会话 1",
  createdAt: "",
  selectedDocumentIds: [],
  messages: []
};

export default function DashboardApp({ initialSection = "workspace", startGraphOpen = false }) {
  const [booted, setBooted] = useState(false);
  const [currentSection, setCurrentSection] = useState(initialSection);
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [auth, setAuth] = useState(EMPTY_AUTH);
  const [debugSettings, setDebugSettings] = useState(DEFAULT_DEBUG);
  const [sessions, setSessions] = useState([BOOTSTRAP_SESSION]);
  const [activeSessionId, setActiveSessionId] = useState(BOOTSTRAP_SESSION.id);

  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [accountPopoverOpen, setAccountPopoverOpen] = useState(false);
  const [authForm, setAuthForm] = useState({ username: "", password: "" });
  const [authBusy, setAuthBusy] = useState(false);
  const [authNotice, setAuthNotice] = useState(
    createNotice("使用管理员账户登录后，可启用上传和远端同步功能。")
  );

  const [documents, setDocuments] = useState([]);
  const [documentsLoaded, setDocumentsLoaded] = useState(false);
  const [documentsBusy, setDocumentsBusy] = useState(false);
  const [documentsError, setDocumentsError] = useState("");
  const [documentNotice, setDocumentNotice] = useState(
    createNotice("上传文件后即可创建新的处理任务。")
  );
  const [librarySearch, setLibrarySearch] = useState("");
  const [libraryStatusFilter, setLibraryStatusFilter] = useState("all");
  const [ragFiles, setRagFiles] = useState([]);
  const [lightragFiles, setLightragFiles] = useState([]);

  const [workspaceNotice, setWorkspaceNotice] = useState(
    createNotice("先选择可用文档，再开始问答或图谱探索。")
  );
  const [question, setQuestion] = useState("");
  const [chatBusy, setChatBusy] = useState(false);

  const [graphOpen, setGraphOpen] = useState(startGraphOpen);
  const [graphBusy, setGraphBusy] = useState(false);
  const [graphNotice, setGraphNotice] = useState(
    createNotice("需要实体上下文时，可为当前文档范围加载知识图谱。")
  );
  const [graphData, setGraphData] = useState(null);
  const [graphSelectedNodeId, setGraphSelectedNodeId] = useState("");
  const [graphContext, setGraphContext] = useState({ documentId: "", focusEntityId: "" });
  const [graphSearch, setGraphSearch] = useState("");
  const [graphSearchResults, setGraphSearchResults] = useState([]);

  const [settingsNotice, setSettingsNotice] = useState(
    createNotice("可以先自由保存本地设置，确认后再同步到后端。")
  );
  const [apiStatusText, setApiStatusText] = useState("尚未检查。");
  const [remoteSettingsPreview, setRemoteSettingsPreview] = useState(
    "加载远端设置后，可在这里查看当前后端快照。"
  );

  const [docPickerOpen, setDocPickerOpen] = useState(false);
  const [docPickerSearch, setDocPickerSearch] = useState("");
  const [docPickerStatusFilter, setDocPickerStatusFilter] = useState("all");
  const [citationSource, setCitationSource] = useState(null);

  const deferredLibrarySearch = useDeferredValue(librarySearch);
  const deferredDocPickerSearch = useDeferredValue(docPickerSearch);

  const apiBase = normalizeText(settings.apiBase || DEFAULT_SETTINGS.apiBase).replace(/\/+$/, "");
  const pageCopy = SECTION_COPY[currentSection] || SECTION_COPY.workspace;
  const currentSectionMeta = NAV_ITEMS.find((item) => item.id === currentSection) || NAV_ITEMS[0];
  const activeSession = sessions.find((session) => session.id === activeSessionId) || sessions[0];
  const readyDocuments = documents.filter((document) => getDocumentStatus(document) === "ready");
  const selectedDocuments = readyDocuments.filter((document) =>
    activeSession?.selectedDocumentIds?.includes(document.id)
  );
  const filteredDocuments = filterDocuments(documents, deferredLibrarySearch, libraryStatusFilter);
  const filteredPickerDocuments = filterDocuments(
    documents,
    deferredDocPickerSearch,
    docPickerStatusFilter
  );
  const selectedGraphNode =
    graphData?.nodes?.find((node) => node.id === graphSelectedNodeId) || graphData?.nodes?.[0] || null;
  const selectedGraphEdges =
    graphData?.edges?.filter(
      (edge) => edge.source === selectedGraphNode?.id || edge.target === selectedGraphNode?.id
    ) || [];
  const processingSignature = documents
    .map((document) => `${document.id}:${getDocumentStatus(document)}:${document.latest_job?.id || ""}`)
    .join("|");
  const accountName = auth.user?.username || "访客";
  const accountInitial = normalizeText(accountName).slice(0, 1) || "访";
  const accountExpiryText = auth.expiresAt
    ? `到期时间 ${formatDateTime(auth.expiresAt)}`
    : "当前没有有效登录会话。";

  useEffect(() => {
    const storedSettings = normalizeSettings(readStoredJson(STORAGE_KEYS.settings, DEFAULT_SETTINGS));
    const storedAuth = normalizeAuthState(readStoredJson(STORAGE_KEYS.auth, EMPTY_AUTH));
    const storedDebug = normalizeDebugSettings(readStoredJson(STORAGE_KEYS.debug, DEFAULT_DEBUG));
    const storedBundle = normalizeSessionBundle(readStoredJson(STORAGE_KEYS.sessions, { sessions: [] }));
    const nextSessions = storedBundle.sessions.length ? storedBundle.sessions : [createSession(1)];
    const nextActiveSessionId =
      storedBundle.activeSessionId && nextSessions.some((session) => session.id === storedBundle.activeSessionId)
        ? storedBundle.activeSessionId
        : nextSessions[0].id;

    setSettings(storedSettings);
    setAuth(storedAuth);
    setDebugSettings(storedDebug);
    setSessions(nextSessions);
    setActiveSessionId(nextActiveSessionId);
    setBooted(true);
  }, []);

  useEffect(() => {
    startTransition(() => setCurrentSection(initialSection));
  }, [initialSection]);

  useEffect(() => {
    if (!booted) return;
    writeStoredJson(STORAGE_KEYS.settings, settings);
  }, [booted, settings]);

  useEffect(() => {
    if (!booted) return;
    writeStoredJson(STORAGE_KEYS.auth, auth);
  }, [booted, auth]);

  useEffect(() => {
    if (!booted) return;
    writeStoredJson(STORAGE_KEYS.debug, debugSettings);
  }, [booted, debugSettings]);

  useEffect(() => {
    if (!booted) return;
    writeStoredJson(STORAGE_KEYS.sessions, { activeSessionId, sessions });
  }, [booted, activeSessionId, sessions]);

  useEffect(() => {
    if (!booted) return;

    if (!sessions.length) {
      const nextSession = createSession(1);
      setSessions([nextSession]);
      setActiveSessionId(nextSession.id);
      return;
    }

    if (!sessions.some((session) => session.id === activeSessionId)) {
      setActiveSessionId(sessions[0].id);
    }
  }, [booted, sessions, activeSessionId]);

  useEffect(() => {
    if (!booted) return;
    void initializeDashboard();
  }, [booted]);

  useEffect(() => {
    if (!booted || !startGraphOpen || graphData || !documentsLoaded) return;
    void loadGraph({});
  }, [booted, startGraphOpen, graphData, documentsLoaded]);

  useEffect(() => {
    if (!documents.length) return;
    const readyIds = new Set(readyDocuments.map((document) => document.id));
    setSessions((current) =>
      current.map((session) => ({
        ...session,
        selectedDocumentIds: session.selectedDocumentIds.filter((id) => readyIds.has(id))
      }))
    );
  }, [documents.length, processingSignature]);

  useEffect(() => {
    if (!graphData?.nodes?.length) return;
    if (graphData.nodes.some((node) => node.id === graphSelectedNodeId)) return;
    setGraphSelectedNodeId(graphData.focus_entity_id || graphData.nodes[0]?.id || "");
  }, [graphData, graphSelectedNodeId]);

  useEffect(() => {
    if (!documents.some((document) => ["queued", "processing"].includes(getDocumentStatus(document)))) return;
    const timer = window.setTimeout(() => {
      void loadDocuments(true);
    }, 4500);
    return () => window.clearTimeout(timer);
  }, [processingSignature]);

  function applyRemoteSettings(data) {
    const remote = normalizeSettings(data || {});
    setSettings((current) => ({
      ...current,
      ...remote,
      llmApiKey: remote.llmApiKey || current.llmApiKey,
      embeddingApiKey: remote.embeddingApiKey || current.embeddingApiKey,
      rerankApiKey: remote.rerankApiKey || current.rerankApiKey
    }));
  }

  function updateSetting(key, value) {
    setSettings((current) => normalizeSettings({ ...current, [key]: value }));
  }

  function updateDebugSetting(key, value) {
    setDebugSettings((current) => normalizeDebugSettings({ ...current, [key]: value }));
  }

  function updateActiveSession(updater) {
    setSessions((current) =>
      current.map((session) => (session.id === activeSession?.id ? updater(session) : session))
    );
  }

  function replaceMessage(sessionId, messageId, nextMessage) {
    setSessions((current) =>
      current.map((session) =>
        session.id === sessionId
          ? {
              ...session,
              messages: session.messages.map((message) =>
                message.id === messageId ? nextMessage : message
              )
            }
          : session
      )
    );
  }

  function resolveGraphDocumentId(preferred = "") {
    return (
      normalizeText(preferred) ||
      graphContext.documentId ||
      activeSession?.selectedDocumentIds?.[0] ||
      readyDocuments[0]?.id ||
      ""
    );
  }

  function ensureAdmin(actionLabel) {
    if (isAdmin(auth)) return true;
    setAuthNotice(createNotice(`${actionLabel}需要管理员账户。`, "warning"));
    setAuthModalOpen(true);
    return false;
  }

  async function initializeDashboard() {
    if (auth.accessToken) {
      await refreshCurrentUser(true);
    }
    await loadRemoteSettings(true);
    await loadDocuments(true);
  }

  async function loadDocuments(silent = false) {
    if (!silent) {
      setDocumentsBusy(true);
      setDocumentNotice(createNotice("正在加载文档库..."));
    }

    try {
      const response = await fetch(`${apiBase}/documents`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      const items = extractDocumentItems(data).sort(sortDocuments);
      setDocuments(items);
      setDocumentsLoaded(true);
      setDocumentsError("");
      if (!silent) {
        setDocumentNotice(createNotice(`已加载 ${items.length} 条文档记录。`, "success"));
      }
    } catch (error) {
      setDocumentsLoaded(true);
      setDocumentsError(error.message);
      if (!silent) {
        setDocumentNotice(createNotice(`加载文档失败：${error.message}`, "error"));
      }
    } finally {
      setDocumentsBusy(false);
    }
  }

  async function loadRemoteSettings(silent = false) {
    if (!silent) setSettingsNotice(createNotice("正在加载远端运行设置..."));

    try {
      const response = await fetch(`${apiBase}/settings/models`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      applyRemoteSettings(data);
      setRemoteSettingsPreview(JSON.stringify(data, null, 2));
      if (!silent) {
        setSettingsNotice(createNotice("远端设置加载成功。", "success"));
      }
    } catch (error) {
      if (!silent) {
        setSettingsNotice(createNotice(`加载远端设置失败：${error.message}`, "error"));
      }
    }
  }

  async function refreshCurrentUser(silent = false) {
    if (!auth.accessToken) return;

    try {
      const response = await fetch(`${apiBase}/auth/me`, {
        headers: { Authorization: `Bearer ${auth.accessToken}` }
      });
      const data = await parseJsonResponse(response);

      if (!response.ok) {
        setAuth(EMPTY_AUTH);
        if (!silent) {
          setAuthNotice(createNotice(extractApiError(data, response.status), "warning"));
        }
        return;
      }

      setAuth((current) => normalizeAuthState({ ...current, user: data?.user || current.user }));
    } catch (error) {
      if (!silent) {
        setAuthNotice(createNotice(`刷新账户信息失败：${error.message}`, "error"));
      }
    }
  }

  async function handleLoginSubmit(event) {
    event?.preventDefault?.();

    const username = normalizeText(authForm.username);
    const password = String(authForm.password || "");

    if (!username || !password) {
      setAuthNotice(createNotice("用户名和密码不能为空。", "error"));
      return;
    }

    setAuthBusy(true);

    try {
      const response = await fetch(`${apiBase}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      setAuth(normalizeAuthState(data));
      setAuthForm({ username: "", password: "" });
      setAuthModalOpen(false);
      setAccountPopoverOpen(false);
      setAuthNotice(createNotice(`已登录为 ${data?.user?.username || username}。`, "success"));
      await loadRemoteSettings(true);
      await loadDocuments(true);
    } catch (error) {
      setAuthNotice(createNotice(`登录失败：${error.message}`, "error"));
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleLogout() {
    if (auth.accessToken) {
      try {
        await fetch(`${apiBase}/auth/logout`, {
          method: "POST",
          headers: { Authorization: `Bearer ${auth.accessToken}` }
        });
      } catch {}
    }

    setAuth(EMPTY_AUTH);
    setAuthModalOpen(false);
    setAccountPopoverOpen(false);
    setAuthNotice(createNotice("已成功退出登录。", "success"));
    await loadRemoteSettings(true);
    await loadDocuments(true);
  }

  async function queueUploadedItems(items, mode) {
    const failures = [];

    for (const item of items) {
      try {
        const response = await fetch(
          `${apiBase}/documents/${encodeURIComponent(item.id)}/process?indexing_type=${encodeURIComponent(mode)}`,
          {
            method: "POST",
            headers: { Authorization: `Bearer ${auth.accessToken}` }
          }
        );
        const data = await parseJsonResponse(response);
        if (!response.ok) throw new Error(extractApiError(data, response.status));
      } catch (error) {
        failures.push(`${item.name}: ${error.message}`);
      }
    }

    return failures;
  }

  async function handleUpload(mode) {
    const modeLabel = formatIndexingMode(mode);
    if (!ensureAdmin(`上传文件到 ${modeLabel}`)) return;

    const files = mode === "rag" ? ragFiles : lightragFiles;
    if (!files.length) {
      setDocumentNotice(createNotice("请先选择一个或多个文件再上传。", "warning"));
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    formData.append("indexing_type", mode);
    formData.append("parser", settings.parser);

    setDocumentNotice(createNotice(`正在上传 ${files.length} 个文件到 ${modeLabel}...`));

    try {
      const response = await fetch(`${apiBase}/documents/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${auth.accessToken}` },
        body: formData
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      const items = extractDocumentItems(data);
      const failures = await queueUploadedItems(items, mode);

      if (mode === "rag") {
        setRagFiles([]);
      } else {
        setLightragFiles([]);
      }

      await loadDocuments(true);

      if (failures.length) {
        setDocumentNotice(createNotice(`上传完成，但有警告：${failures.join(" | ")}`, "warning"));
      } else {
        setDocumentNotice(createNotice(`${modeLabel} 上传完成，处理任务已入队。`, "success"));
      }
    } catch (error) {
      setDocumentNotice(createNotice(`上传失败：${error.message}`, "error"));
    }
  }

  async function handleProcessDocument(documentId, mode) {
    const modeLabel = formatIndexingMode(mode);
    if (!ensureAdmin(`启动 ${modeLabel} 处理`)) return;

    setDocumentNotice(createNotice(`正在提交 ${modeLabel} 处理任务...`));

    try {
      const response = await fetch(
        `${apiBase}/documents/${encodeURIComponent(documentId)}/process?indexing_type=${encodeURIComponent(mode)}`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${auth.accessToken}` }
        }
      );
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("处理任务已成功加入队列。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`提交处理任务失败：${error.message}`, "error"));
    }
  }

  async function handleRetryDocument(documentId, jobId) {
    if (!ensureAdmin("重试失败的处理任务")) return;

    try {
      const response = await fetch(
        `${apiBase}/documents/${encodeURIComponent(documentId)}/jobs/${encodeURIComponent(jobId)}/retry`,
        {
          method: "POST",
          headers: { Authorization: `Bearer ${auth.accessToken}` }
        }
      );
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("重试任务已成功加入队列。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`重试失败：${error.message}`, "error"));
    }
  }

  async function handleCancelJob(jobId) {
    if (!ensureAdmin("取消处理任务")) return;

    try {
      const response = await fetch(`${apiBase}/documents/jobs/${encodeURIComponent(jobId)}/cancel`, {
        method: "POST",
        headers: { Authorization: `Bearer ${auth.accessToken}` }
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("处理任务已取消。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`取消失败：${error.message}`, "error"));
    }
  }

  async function handleDeleteDocument(documentId) {
    if (!ensureAdmin("删除文档")) return;
    if (typeof window !== "undefined" && !window.confirm("确定要永久删除这份文档吗？")) return;

    try {
      const response = await fetch(`${apiBase}/documents/${encodeURIComponent(documentId)}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${auth.accessToken}` }
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("文档已删除。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`删除失败：${error.message}`, "error"));
    }
  }

  async function handleSubmitChat() {
    const prompt = normalizeText(question);
    if (!prompt || chatBusy || !activeSession) return;

    const sessionId = activeSession.id;
    const pendingId = createId("message");
    const nextTitle =
      activeSession.messages.length === 0 && /^会话 \d+$/.test(activeSession.title)
        ? prompt.slice(0, 24)
        : activeSession.title;

    setSessions((current) =>
      current.map((session) =>
        session.id === sessionId
          ? {
              ...session,
              title: nextTitle,
              messages: [
                ...session.messages,
                {
                  id: createId("message"),
                  role: "user",
                  content: prompt,
                  createdAt: new Date().toISOString(),
                  sources: []
                },
                {
                  id: pendingId,
                  role: "assistant",
                  content: "正在整理答案...",
                  createdAt: new Date().toISOString(),
                  sources: [],
                  pending: true
                }
              ]
            }
          : session
      )
    );

    setQuestion("");
    setChatBusy(true);
    setWorkspaceNotice(createNotice("正在将问题提交到后端..."));

    try {
      const response = await fetch(`${apiBase}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...optionalAuthHeaders(auth)
        },
        body: JSON.stringify(
          buildChatPayload({
            question: prompt,
            settings,
            session: activeSession,
            debugSettings
          })
        )
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      replaceMessage(sessionId, pendingId, {
        id: pendingId,
        role: "assistant",
        content: String(data?.answer || ""),
        createdAt: new Date().toISOString(),
        sources: Array.isArray(data?.sources) ? data.sources : [],
        appliedSettings: data?.applied_settings || null,
        focusEntityId: normalizeText(data?.focus_entity_id),
        focusEntityLabel: normalizeText(data?.focus_entity_label),
        focusDocumentId: normalizeText(data?.focus_document_id)
      });

      setWorkspaceNotice(createNotice("已成功收到回答。", "success"));

      if (data?.graph?.nodes?.length || data?.graph?.edges?.length) {
        const nextGraph = normalizeGraphData(data.graph);
        setGraphData(nextGraph);
        setGraphSelectedNodeId(nextGraph.focus_entity_id || nextGraph.nodes[0]?.id || "");
        setGraphContext({
          documentId: nextGraph.document_id || normalizeText(data?.focus_document_id),
          focusEntityId: nextGraph.focus_entity_id || normalizeText(data?.focus_entity_id)
        });
        setGraphOpen(true);
        setGraphNotice(createNotice("图谱上下文已根据问答结果更新。", "success"));
      } else {
        await loadGraph({
          documentId: normalizeText(data?.focus_document_id),
          focusEntityId: normalizeText(data?.focus_entity_id)
        });
      }
    } catch (error) {
      replaceMessage(sessionId, pendingId, {
        id: pendingId,
        role: "assistant",
        content: `回答请求失败：${error.message}`,
        createdAt: new Date().toISOString(),
        sources: [],
        error: true
      });
      setWorkspaceNotice(createNotice(`问答请求失败：${error.message}`, "error"));
    } finally {
      setChatBusy(false);
    }
  }

  async function loadGraph(context = {}) {
    setGraphBusy(true);
    setGraphOpen(true);
    setGraphNotice(createNotice("正在加载图谱..."));

    try {
      const documentId = resolveGraphDocumentId(context.documentId);
      const focusEntityId = normalizeText(context.focusEntityId);

      if (!documentId && !focusEntityId) {
        setGraphData(null);
        setGraphNotice(createNotice("请先选择可用文档或图谱搜索结果。", "warning"));
        return;
      }

      const params = new URLSearchParams({
        hops: String(settings.graphFocusDepth),
        limit: String(settings.graphNodeLimit)
      });
      if (documentId) params.set("document_id", documentId);
      if (focusEntityId) params.set("focus_entity_id", focusEntityId);

      const response = await fetch(`${apiBase}/kg/graph?${params.toString()}`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      const nextGraph = normalizeGraphData(data);
      setGraphData(nextGraph);
      setGraphSelectedNodeId(nextGraph.focus_entity_id || nextGraph.nodes[0]?.id || "");
      setGraphContext({
        documentId: nextGraph.document_id || documentId,
        focusEntityId: nextGraph.focus_entity_id || focusEntityId
      });

      if (nextGraph.nodes.length) {
        setGraphNotice(createNotice(`已加载 ${nextGraph.nodes.length} 个图谱节点。`, "success"));
      } else {
        setGraphNotice(createNotice("图谱请求成功，但没有返回节点。", "warning"));
      }
    } catch (error) {
      setGraphNotice(createNotice(`加载图谱失败：${error.message}`, "error"));
    } finally {
      setGraphBusy(false);
    }
  }

  async function handleSearchGraph() {
    const query = normalizeText(graphSearch);
    if (!query) {
      setGraphSearchResults([]);
      setGraphNotice(createNotice("搜索图谱前请输入关键词。", "warning"));
      return;
    }

    setGraphBusy(true);

    try {
      const params = new URLSearchParams({
        q: query,
        limit: String(settings.graphNodeLimit)
      });
      const documentId = resolveGraphDocumentId();
      if (documentId) params.set("document_id", documentId);

      const response = await fetch(`${apiBase}/kg/search?${params.toString()}`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      const items = Array.isArray(data?.items) ? data.items : [];
      setGraphSearchResults(items);

      if (items.length) {
        setGraphNotice(createNotice(`找到 ${items.length} 个匹配的图谱项。`, "success"));
      } else {
        setGraphNotice(createNotice("没有找到匹配的图谱结果。", "warning"));
      }
    } catch (error) {
      setGraphNotice(createNotice(`图谱搜索失败：${error.message}`, "error"));
    } finally {
      setGraphBusy(false);
    }
  }

  async function handlePingApi() {
    setApiStatusText("正在检查后端 API...");

    try {
      const response = await fetch(`${apiBase}/settings/models`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      setApiStatusText(`连接正常，当前 LLM：${data?.llm_model || settings.llmModel}`);
      setSettingsNotice(createNotice("后端 API 可正常访问。", "success"));
    } catch (error) {
      setApiStatusText(`连接失败：${error.message}`);
      setSettingsNotice(createNotice(`后端 API 检查失败：${error.message}`, "error"));
    }
  }

  function handleSaveLocalSettings() {
    writeStoredJson(STORAGE_KEYS.settings, settings);
    setSettingsNotice(createNotice("本地设置已保存。", "success"));
  }

  async function handleSyncRemoteSettings() {
    if (!ensureAdmin("同步远端设置")) return;

    setSettingsNotice(createNotice("正在把本地设置同步到后端..."));

    try {
      const response = await fetch(`${apiBase}/settings/models`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${auth.accessToken}`
        },
        body: JSON.stringify(buildRemoteSettingsPayload(settings))
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      applyRemoteSettings(data);
      setRemoteSettingsPreview(JSON.stringify(data, null, 2));
      setSettingsNotice(createNotice("远端设置同步成功。", "success"));
    } catch (error) {
      setSettingsNotice(createNotice(`远端同步失败：${error.message}`, "error"));
    }
  }

  return (
    <div className="dashboard-app">
      <div className="dashboard-shell">
        <header className="dashboard-topbar">
          <div className="topbar-brand">
            <div className="brand-mark">EKG</div>
            <div>
              <p className="eyebrow">企业级知识图谱</p>
              <h1 className="brand-title">知识中枢控制台</h1>
              <p className="brand-copy">文档处理、检索问答与图谱查看统一在一个界面完成。</p>
            </div>
          </div>

          <nav className="topbar-nav" aria-label="主导航">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.id}
                href={item.href}
                className={`nav-link ${currentSection === item.id ? "is-active" : ""}`}
                onClick={() =>
                  startTransition(() => {
                    setCurrentSection(item.id);
                    setAccountPopoverOpen(false);
                  })
                }
              >
                <span className="nav-copy">
                  <strong>{item.label}</strong>
                  <small>{item.kicker}</small>
                </span>
              </Link>
            ))}
          </nav>

          <div className="topbar-tools">
            <div className="topbar-mini-metrics">
              <div className="topbar-stat">
                <span>就绪文档</span>
                <strong>{readyDocuments.length}</strong>
              </div>
              <div className="topbar-stat">
                <span>检索模式</span>
                <strong>{formatRetrievalMode(settings.retrievalMode)}</strong>
              </div>
            </div>

            <div className="account-menu">
              {accountPopoverOpen ? (
                <button
                  className="account-popover-backdrop"
                  type="button"
                  aria-label="关闭账户菜单"
                  onClick={() => setAccountPopoverOpen(false)}
                />
              ) : null}

              <button
                className={`account-trigger ${accountPopoverOpen ? "is-open" : ""}`}
                type="button"
                onClick={() => setAccountPopoverOpen((open) => !open)}
              >
                <span className="account-trigger-avatar">{accountInitial}</span>
                <span className="account-trigger-copy">
                  <strong>{accountName}</strong>
                  <small>{summarizeRole(auth)}</small>
                </span>
              </button>

              {accountPopoverOpen ? (
                <section className="account-popover">
                  <div className="panel-row">
                    <div>
                      <p className="eyebrow">账户</p>
                      <h3>账户状态</h3>
                    </div>
                    <StatusPill tone={auth.accessToken ? "success" : "neutral"}>
                      {summarizeRole(auth)}
                    </StatusPill>
                  </div>

                  <div className="account-card">
                    <strong>{accountName}</strong>
                    <span>{summarizeRole(auth)}</span>
                    <small>{accountExpiryText}</small>
                  </div>

                  <FeedbackBanner notice={authNotice} compact />

                  <div className="action-row">
                    <button
                      className="button button-primary"
                      type="button"
                      onClick={() => {
                        setAccountPopoverOpen(false);
                        setAuthModalOpen(true);
                      }}
                    >
                      {auth.accessToken ? "切换账户" : "登录"}
                    </button>
                    <button
                      className="button button-secondary"
                      type="button"
                      onClick={() => void handleLogout()}
                      disabled={!auth.accessToken}
                    >
                      退出登录
                    </button>
                  </div>
                </section>
              ) : null}
            </div>
          </div>
        </header>

        <main className="dashboard-main">
          <section className="overview-grid">
            <header className="hero-panel">
              <div>
                <p className="eyebrow">{currentSectionMeta.kicker}</p>
                <h2>{pageCopy.title}</h2>
                <p className="hero-summary">{pageCopy.summary}</p>
              </div>

              <div className="hero-metrics">
                <MetricCard label="当前权限" value={summarizeRole(auth)} />
                <MetricCard label="已选文档" value={String(selectedDocuments.length)} />
                <MetricCard label="消息数" value={String(activeSession?.messages?.length || 0)} />
              </div>
            </header>

            <section className="panel-card session-panel">
              <div className="panel-row">
                <div>
                  <p className="eyebrow">会话</p>
                  <h3>聊天会话</h3>
                </div>
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={() => {
                    const next = createSession(sessions.length + 1);
                    startTransition(() => {
                      setSessions((current) => [next, ...current]);
                      setActiveSessionId(next.id);
                    });
                    setWorkspaceNotice(createNotice("已创建新的空白会话。", "success"));
                  }}
                >
                  新建会话
                </button>
              </div>

              <div className="session-list">
                {sessions.map((session) => (
                  <button
                    key={session.id}
                    type="button"
                    className={`session-card ${session.id === activeSession?.id ? "is-active" : ""}`}
                    onClick={() => setActiveSessionId(session.id)}
                  >
                    <strong>{session.title}</strong>
                    <span>{session.messages.length} 条消息</span>
                    <small>{formatShortDate(session.createdAt)}</small>
                  </button>
                ))}
              </div>
            </section>
          </section>

          <div className="section-scroller">
            {currentSection === "workspace" ? (
              <WorkspaceSection
                activeSession={activeSession}
                selectedDocuments={selectedDocuments}
                workspaceNotice={workspaceNotice}
                onOpenDocPicker={() => setDocPickerOpen(true)}
                onRefreshDocuments={() => loadDocuments(false)}
                onClearSession={() =>
                  updateActiveSession((session) => ({
                    ...session,
                    messages: []
                  }))
                }
                question={question}
                setQuestion={setQuestion}
                chatBusy={chatBusy}
                onSubmitChat={handleSubmitChat}
                graphOpen={graphOpen}
                onToggleGraph={() => setGraphOpen((value) => !value)}
                onLoadGraph={() => loadGraph({})}
                onExportGraph={() =>
                  graphData?.nodes?.length || graphData?.edges?.length
                    ? downloadJson("knowledge-graph.json", graphData)
                    : setGraphNotice(createNotice("请先加载图谱再导出。", "warning"))
                }
                graphSearch={graphSearch}
                setGraphSearch={setGraphSearch}
                onSearchGraph={handleSearchGraph}
                graphBusy={graphBusy}
                graphNotice={graphNotice}
                graphData={graphData}
                graphSelectedNodeId={graphSelectedNodeId}
                onSelectGraphNode={setGraphSelectedNodeId}
                selectedGraphNode={selectedGraphNode}
                selectedGraphEdges={selectedGraphEdges}
                graphSearchResults={graphSearchResults}
                onOpenSource={setCitationSource}
                onOpenSearchResult={(item) =>
                  loadGraph({
                    documentId: item.document_id,
                    focusEntityId: item.id
                  })
                }
              />
            ) : null}

            {currentSection === "documents" ? (
              <DocumentsSection
                ragFiles={ragFiles}
                setRagFiles={setRagFiles}
                lightragFiles={lightragFiles}
                setLightragFiles={setLightragFiles}
                onUpload={handleUpload}
                librarySearch={librarySearch}
                setLibrarySearch={setLibrarySearch}
                libraryStatusFilter={libraryStatusFilter}
                setLibraryStatusFilter={setLibraryStatusFilter}
                onRefreshDocuments={() => loadDocuments(false)}
                documentsBusy={documentsBusy}
                documentNotice={documentNotice}
                documentsError={documentsError}
                documentsLoaded={documentsLoaded}
                filteredDocuments={filteredDocuments}
                onProcessDocument={handleProcessDocument}
                onRetryDocument={handleRetryDocument}
                onCancelJob={handleCancelJob}
                onDeleteDocument={handleDeleteDocument}
              />
            ) : null}

            {currentSection === "settings" ? (
              <SettingsSection
                settings={settings}
                updateSetting={updateSetting}
                debugSettings={debugSettings}
                updateDebugSetting={updateDebugSetting}
                settingsNotice={settingsNotice}
                apiStatusText={apiStatusText}
                auth={auth}
                onPingApi={handlePingApi}
                onLoadRemoteSettings={() => loadRemoteSettings(false)}
                onSaveLocalSettings={handleSaveLocalSettings}
                onSyncRemoteSettings={handleSyncRemoteSettings}
                remoteSettingsPreview={remoteSettingsPreview}
              />
            ) : null}
          </div>
        </main>
      </div>

      <ModalShell open={authModalOpen} title="账户登录" onClose={() => setAuthModalOpen(false)}>
        <form className="modal-form" onSubmit={handleLoginSubmit}>
          <label className="field-block">
            <span>用户名</span>
            <input
              type="text"
              value={authForm.username}
              onChange={(event) =>
                setAuthForm((current) => ({ ...current, username: event.target.value }))
              }
              autoComplete="username"
            />
          </label>

          <label className="field-block">
            <span>密码</span>
            <input
              type="password"
              value={authForm.password}
              onChange={(event) =>
                setAuthForm((current) => ({ ...current, password: event.target.value }))
              }
              autoComplete="current-password"
            />
          </label>

          <FeedbackBanner notice={authNotice} />

          <div className="action-row action-row-end">
            <button className="button button-secondary" type="button" onClick={() => setAuthModalOpen(false)}>
              关闭
            </button>
            <button className="button button-primary" type="submit" disabled={authBusy}>
              {authBusy ? "登录中..." : "登录"}
            </button>
          </div>
        </form>
      </ModalShell>

      <ModalShell open={docPickerOpen} title="选择会话文档" onClose={() => setDocPickerOpen(false)} wide>
        <div className="modal-toolbar">
          <input
            type="text"
            value={docPickerSearch}
            onChange={(event) => setDocPickerSearch(event.target.value)}
            placeholder="按名称、文件类型、解析器或模式搜索文档"
          />

          <select value={docPickerStatusFilter} onChange={(event) => setDocPickerStatusFilter(event.target.value)}>
            {STATUS_FILTER_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>

          <div className="action-row">
            <button
              className="button button-secondary"
              type="button"
              onClick={() =>
                updateActiveSession((session) => ({
                  ...session,
                  selectedDocumentIds: Array.from(
                    new Set([
                      ...session.selectedDocumentIds,
                      ...filteredPickerDocuments
                        .filter((document) => getDocumentStatus(document) === "ready")
                        .map((document) => document.id)
                    ])
                  )
                }))
              }
            >
              选择可用项
            </button>

            <button
              className="button button-secondary"
              type="button"
              onClick={() =>
                updateActiveSession((session) => ({
                  ...session,
                  selectedDocumentIds: []
                }))
              }
            >
              清空
            </button>
          </div>
        </div>

        <div className="picker-list">
          {filteredPickerDocuments.length ? (
            filteredPickerDocuments.map((document) => {
              const ready = getDocumentStatus(document) === "ready";
              const checked = activeSession?.selectedDocumentIds?.includes(document.id);

              return (
                <label key={document.id} className={`picker-item ${ready ? "" : "is-disabled"}`}>
                  <input
                    type="checkbox"
                    checked={!!checked}
                    disabled={!ready}
                    onChange={() =>
                      updateActiveSession((session) => ({
                        ...session,
                        selectedDocumentIds: checked
                          ? session.selectedDocumentIds.filter((id) => id !== document.id)
                          : [...session.selectedDocumentIds, document.id]
                      }))
                    }
                  />

                  <div>
                    <strong>{document.name}</strong>
                    <span>
                      {document.file_type.toUpperCase()}，解析器 {document.parser}
                    </span>
                  </div>

                  <StatusPill tone={getStatusTone(getDocumentStatus(document))}>
                    {getStatusLabel(getDocumentStatus(document))}
                  </StatusPill>
                </label>
              );
            })
          ) : (
            <div className="empty-block">没有文档符合当前筛选条件。</div>
          )}
        </div>
      </ModalShell>

      <ModalShell open={!!citationSource} title="来源引用" onClose={() => setCitationSource(null)}>
        {citationSource ? (
          <div className="citation-stack">
            <div className="citation-meta">
              <strong>{citationSource.document || "来源"}</strong>
              <span>相关度：{Number(citationSource.score || 0).toFixed(3)}</span>
              <span>页码：{citationSource.page ?? "-"}</span>
              <span>片段：{citationSource.chunk ?? "-"}</span>
            </div>
            <div className="citation-body">{citationSource.snippet || "没有返回引用片段。"}</div>
          </div>
        ) : null}
      </ModalShell>
    </div>
  );
}
