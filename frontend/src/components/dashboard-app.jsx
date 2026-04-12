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
  formatShortDate,
  getDocumentStatus,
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
  summarizeRole,
  writeStoredJson,
  sortDocuments,
  downloadJson
} from "../lib/dashboard";

const BOOTSTRAP_SESSION = {
  id: "session-bootstrap",
  title: "Session 1",
  createdAt: "",
  selectedDocumentIds: [],
  messages: []
};

const STATUS_FILTERS = ["all", "ready", "uploaded", "queued", "processing", "failed", "cancelled"];

export default function DashboardApp({ initialSection = "workspace", startGraphOpen = false }) {
  const [booted, setBooted] = useState(false);
  const [currentSection, setCurrentSection] = useState(initialSection);
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [auth, setAuth] = useState(EMPTY_AUTH);
  const [debugSettings, setDebugSettings] = useState(DEFAULT_DEBUG);
  const [sessions, setSessions] = useState([BOOTSTRAP_SESSION]);
  const [activeSessionId, setActiveSessionId] = useState(BOOTSTRAP_SESSION.id);

  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authForm, setAuthForm] = useState({ username: "", password: "" });
  const [authBusy, setAuthBusy] = useState(false);
  const [authNotice, setAuthNotice] = useState(
    createNotice("Sign in with an administrator account to unlock uploads and remote sync.")
  );

  const [documents, setDocuments] = useState([]);
  const [documentsLoaded, setDocumentsLoaded] = useState(false);
  const [documentsBusy, setDocumentsBusy] = useState(false);
  const [documentsError, setDocumentsError] = useState("");
  const [documentNotice, setDocumentNotice] = useState(
    createNotice("Upload files to start new processing jobs.")
  );
  const [librarySearch, setLibrarySearch] = useState("");
  const [libraryStatusFilter, setLibraryStatusFilter] = useState("all");
  const [ragFiles, setRagFiles] = useState([]);
  const [lightragFiles, setLightragFiles] = useState([]);

  const [workspaceNotice, setWorkspaceNotice] = useState(
    createNotice("Select ready documents, then start a chat or graph exploration.")
  );
  const [question, setQuestion] = useState("");
  const [chatBusy, setChatBusy] = useState(false);

  const [graphOpen, setGraphOpen] = useState(startGraphOpen);
  const [graphBusy, setGraphBusy] = useState(false);
  const [graphNotice, setGraphNotice] = useState(
    createNotice("Load a graph for the current document scope when you need entity context.")
  );
  const [graphData, setGraphData] = useState(null);
  const [graphSelectedNodeId, setGraphSelectedNodeId] = useState("");
  const [graphContext, setGraphContext] = useState({ documentId: "", focusEntityId: "" });
  const [graphSearch, setGraphSearch] = useState("");
  const [graphSearchResults, setGraphSearchResults] = useState([]);

  const [settingsNotice, setSettingsNotice] = useState(
    createNotice("Save local settings freely, then sync approved values to the backend.")
  );
  const [apiStatusText, setApiStatusText] = useState("Not checked yet.");
  const [remoteSettingsPreview, setRemoteSettingsPreview] = useState(
    "Load remote settings to inspect the current backend snapshot."
  );

  const [docPickerOpen, setDocPickerOpen] = useState(false);
  const [docPickerSearch, setDocPickerSearch] = useState("");
  const [docPickerStatusFilter, setDocPickerStatusFilter] = useState("all");
  const [citationSource, setCitationSource] = useState(null);

  const deferredLibrarySearch = useDeferredValue(librarySearch);
  const deferredDocPickerSearch = useDeferredValue(docPickerSearch);

  const apiBase = normalizeText(settings.apiBase || DEFAULT_SETTINGS.apiBase).replace(/\/+$/, "");
  const pageCopy = SECTION_COPY[currentSection] || SECTION_COPY.workspace;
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
    setAuthNotice(createNotice(`${actionLabel} requires an administrator account.`, "warning"));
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
      setDocumentNotice(createNotice("Loading document library..."));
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
        setDocumentNotice(createNotice(`Loaded ${items.length} document entries.`, "success"));
      }
    } catch (error) {
      setDocumentsLoaded(true);
      setDocumentsError(error.message);
      if (!silent) {
        setDocumentNotice(createNotice(`Failed to load documents: ${error.message}`, "error"));
      }
    } finally {
      setDocumentsBusy(false);
    }
  }

  async function loadRemoteSettings(silent = false) {
    if (!silent) setSettingsNotice(createNotice("Loading remote runtime settings..."));

    try {
      const response = await fetch(`${apiBase}/settings/models`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      applyRemoteSettings(data);
      setRemoteSettingsPreview(JSON.stringify(data, null, 2));
      if (!silent) {
        setSettingsNotice(createNotice("Remote settings loaded successfully.", "success"));
      }
    } catch (error) {
      if (!silent) {
        setSettingsNotice(createNotice(`Failed to load remote settings: ${error.message}`, "error"));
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
        setAuthNotice(createNotice(`Failed to refresh account profile: ${error.message}`, "error"));
      }
    }
  }

  async function handleLoginSubmit(event) {
    event?.preventDefault?.();

    const username = normalizeText(authForm.username);
    const password = String(authForm.password || "");

    if (!username || !password) {
      setAuthNotice(createNotice("Username and password are required.", "error"));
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
      setAuthNotice(createNotice(`Signed in as ${data?.user?.username || username}.`, "success"));
      await loadRemoteSettings(true);
      await loadDocuments(true);
    } catch (error) {
      setAuthNotice(createNotice(`Login failed: ${error.message}`, "error"));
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
    setAuthNotice(createNotice("Signed out successfully.", "success"));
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
    if (!ensureAdmin(`Uploading files to ${mode.toUpperCase()}`)) return;

    const files = mode === "rag" ? ragFiles : lightragFiles;
    if (!files.length) {
      setDocumentNotice(createNotice("Choose one or more files before uploading.", "warning"));
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    formData.append("indexing_type", mode);
    formData.append("parser", settings.parser);

    setDocumentNotice(createNotice(`Uploading ${files.length} file(s)...`));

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
        setDocumentNotice(createNotice(`Upload finished with warnings: ${failures.join(" | ")}`, "warning"));
      } else {
        setDocumentNotice(
          createNotice(`${mode.toUpperCase()} upload finished and processing was queued.`, "success")
        );
      }
    } catch (error) {
      setDocumentNotice(createNotice(`Upload failed: ${error.message}`, "error"));
    }
  }

  async function handleProcessDocument(documentId, mode) {
    if (!ensureAdmin(`Starting ${mode.toUpperCase()} processing`)) return;

    setDocumentNotice(createNotice(`Queueing ${mode.toUpperCase()} processing...`));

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
      setDocumentNotice(createNotice("Processing job queued successfully.", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`Failed to queue processing: ${error.message}`, "error"));
    }
  }

  async function handleRetryDocument(documentId, jobId) {
    if (!ensureAdmin("Retrying a failed processing job")) return;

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
      setDocumentNotice(createNotice("Retry job queued successfully.", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`Retry failed: ${error.message}`, "error"));
    }
  }

  async function handleCancelJob(jobId) {
    if (!ensureAdmin("Cancelling a processing job")) return;

    try {
      const response = await fetch(`${apiBase}/documents/jobs/${encodeURIComponent(jobId)}/cancel`, {
        method: "POST",
        headers: { Authorization: `Bearer ${auth.accessToken}` }
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("Processing job cancelled.", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`Cancel failed: ${error.message}`, "error"));
    }
  }

  async function handleDeleteDocument(documentId) {
    if (!ensureAdmin("Deleting a document")) return;
    if (typeof window !== "undefined" && !window.confirm("Delete this document permanently?")) return;

    try {
      const response = await fetch(`${apiBase}/documents/${encodeURIComponent(documentId)}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${auth.accessToken}` }
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      await loadDocuments(true);
      setDocumentNotice(createNotice("Document deleted successfully.", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`Delete failed: ${error.message}`, "error"));
    }
  }

  async function handleSubmitChat() {
    const prompt = normalizeText(question);
    if (!prompt || chatBusy || !activeSession) return;

    const sessionId = activeSession.id;
    const pendingId = createId("message");
    const nextTitle =
      activeSession.messages.length === 0 && /^Session \d+$/.test(activeSession.title)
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
                  content: "Thinking through the answer...",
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
    setWorkspaceNotice(createNotice("Submitting your question to the backend..."));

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

      setWorkspaceNotice(createNotice("Answer received successfully.", "success"));

      if (data?.graph?.nodes?.length || data?.graph?.edges?.length) {
        const nextGraph = normalizeGraphData(data.graph);
        setGraphData(nextGraph);
        setGraphSelectedNodeId(nextGraph.focus_entity_id || nextGraph.nodes[0]?.id || "");
        setGraphContext({
          documentId: nextGraph.document_id || normalizeText(data?.focus_document_id),
          focusEntityId: nextGraph.focus_entity_id || normalizeText(data?.focus_entity_id)
        });
        setGraphOpen(true);
        setGraphNotice(createNotice("Graph context updated from the chat response.", "success"));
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
        content: `The answer request failed: ${error.message}`,
        createdAt: new Date().toISOString(),
        sources: [],
        error: true
      });
      setWorkspaceNotice(createNotice(`Chat request failed: ${error.message}`, "error"));
    } finally {
      setChatBusy(false);
    }
  }

  async function loadGraph(context = {}) {
    setGraphBusy(true);
    setGraphOpen(true);
    setGraphNotice(createNotice("Loading graph..."));

    try {
      const documentId = resolveGraphDocumentId(context.documentId);
      const focusEntityId = normalizeText(context.focusEntityId);

      if (!documentId && !focusEntityId) {
        setGraphData(null);
        setGraphNotice(createNotice("Select a ready document or graph search result first.", "warning"));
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
        setGraphNotice(createNotice(`Loaded ${nextGraph.nodes.length} graph node(s).`, "success"));
      } else {
        setGraphNotice(createNotice("The graph request succeeded but returned no nodes.", "warning"));
      }
    } catch (error) {
      setGraphNotice(createNotice(`Failed to load graph: ${error.message}`, "error"));
    } finally {
      setGraphBusy(false);
    }
  }

  async function handleSearchGraph() {
    const query = normalizeText(graphSearch);
    if (!query) {
      setGraphSearchResults([]);
      setGraphNotice(createNotice("Enter a keyword before searching the graph.", "warning"));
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
        setGraphNotice(createNotice(`Found ${items.length} matching graph item(s).`, "success"));
      } else {
        setGraphNotice(createNotice("No graph search matches were found.", "warning"));
      }
    } catch (error) {
      setGraphNotice(createNotice(`Graph search failed: ${error.message}`, "error"));
    } finally {
      setGraphBusy(false);
    }
  }

  async function handlePingApi() {
    setApiStatusText("Checking backend API...");

    try {
      const response = await fetch(`${apiBase}/settings/models`, {
        headers: optionalAuthHeaders(auth)
      });
      const data = await parseJsonResponse(response);
      if (!response.ok) throw new Error(extractApiError(data, response.status));

      setApiStatusText(`Connected. Active LLM: ${data?.llm_model || settings.llmModel}`);
      setSettingsNotice(createNotice("Backend API is reachable.", "success"));
    } catch (error) {
      setApiStatusText(`Connection failed: ${error.message}`);
      setSettingsNotice(createNotice(`Backend API check failed: ${error.message}`, "error"));
    }
  }

  function handleSaveLocalSettings() {
    writeStoredJson(STORAGE_KEYS.settings, settings);
    setSettingsNotice(createNotice("Local settings saved.", "success"));
  }

  async function handleSyncRemoteSettings() {
    if (!ensureAdmin("Syncing remote settings")) return;

    setSettingsNotice(createNotice("Syncing local settings to the backend..."));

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
      setSettingsNotice(createNotice("Remote settings synced successfully.", "success"));
    } catch (error) {
      setSettingsNotice(createNotice(`Remote sync failed: ${error.message}`, "error"));
    }
  }

  return (
    <div className="dashboard-app">
      <div className="dashboard-shell">
        <aside className="dashboard-sidebar">
          <div className="brand-card">
            <div className="brand-mark">EKG</div>
            <div>
              <p className="eyebrow">Enterprise Knowledge Graph</p>
              <h1>Blue-white retrieval cockpit</h1>
              <p className="brand-copy">
                A React workspace for document processing, retrieval chat, and knowledge graph review.
              </p>
            </div>
          </div>

          <nav className="sidebar-nav">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.id}
                href={item.href}
                className={`nav-link ${currentSection === item.id ? "is-active" : ""}`}
                onClick={() => startTransition(() => setCurrentSection(item.id))}
              >
                <span className="nav-copy">
                  <strong>{item.label}</strong>
                  <small>{item.kicker}</small>
                </span>
              </Link>
            ))}
          </nav>

          <section className="sidebar-panel">
            <div className="panel-row">
              <div>
                <p className="eyebrow">Sessions</p>
                <h2>Conversation history</h2>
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
                  setWorkspaceNotice(createNotice("Created a new empty session.", "success"));
                }}
              >
                New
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
                  <span>{session.messages.length} messages</span>
                  <small>{formatShortDate(session.createdAt)}</small>
                </button>
              ))}
            </div>
          </section>

          <section className="sidebar-panel">
            <div className="panel-row">
              <div>
                <p className="eyebrow">Access</p>
                <h2>Account status</h2>
              </div>
              <StatusPill tone={auth.accessToken ? "success" : "neutral"}>
                {summarizeRole(auth)}
              </StatusPill>
            </div>

            <div className="account-card">
              <strong>{auth.user?.username || "Guest"}</strong>
              <span>{summarizeRole(auth)}</span>
              <small>
                {auth.expiresAt ? `Expires at ${formatDateTime(auth.expiresAt)}` : "No active session."}
              </small>
            </div>

            <FeedbackBanner notice={authNotice} compact />

            <div className="action-row">
              <button className="button button-primary" type="button" onClick={() => setAuthModalOpen(true)}>
                {auth.accessToken ? "Switch account" : "Sign in"}
              </button>
              <button
                className="button button-secondary"
                type="button"
                onClick={handleLogout}
                disabled={!auth.accessToken}
              >
                Sign out
              </button>
            </div>
          </section>

          <section className="sidebar-panel sidebar-stats">
            <MetricCard label="Ready docs" value={String(readyDocuments.length)} />
            <MetricCard label="Retrieval mode" value={settings.retrievalMode.toUpperCase()} />
            <MetricCard label="Graph node limit" value={String(settings.graphNodeLimit)} />
          </section>
        </aside>

        <main className="dashboard-main">
          <header className="hero-panel">
            <div>
              <p className="eyebrow">{currentSection}</p>
              <h2>{pageCopy.title}</h2>
              <p className="hero-summary">{pageCopy.summary}</p>
            </div>

            <div className="hero-metrics">
              <MetricCard label="Access" value={summarizeRole(auth)} />
              <MetricCard label="Selected docs" value={String(selectedDocuments.length)} />
              <MetricCard label="Messages" value={String(activeSession?.messages?.length || 0)} />
            </div>
          </header>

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
                    : setGraphNotice(createNotice("Load a graph before exporting it.", "warning"))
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

      <ModalShell open={authModalOpen} title="Sign in" onClose={() => setAuthModalOpen(false)}>
        <form className="modal-form" onSubmit={handleLoginSubmit}>
          <label className="field-block">
            <span>Username</span>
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
            <span>Password</span>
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
              Close
            </button>
            <button className="button button-primary" type="submit" disabled={authBusy}>
              {authBusy ? "Signing in..." : "Sign in"}
            </button>
          </div>
        </form>
      </ModalShell>

      <ModalShell open={docPickerOpen} title="Select session documents" onClose={() => setDocPickerOpen(false)} wide>
        <div className="modal-toolbar">
          <input
            type="text"
            value={docPickerSearch}
            onChange={(event) => setDocPickerSearch(event.target.value)}
            placeholder="Search documents by name, file type, parser, or mode"
          />

          <select value={docPickerStatusFilter} onChange={(event) => setDocPickerStatusFilter(event.target.value)}>
            {STATUS_FILTERS.map((option) => (
              <option key={option} value={option}>
                {option}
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
              Select ready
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
              Clear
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
                      {document.file_type.toUpperCase()} and parser {document.parser}
                    </span>
                  </div>

                  <StatusPill tone={getStatusTone(getDocumentStatus(document))}>
                    {getDocumentStatus(document)}
                  </StatusPill>
                </label>
              );
            })
          ) : (
            <div className="empty-block">No documents match the current picker filters.</div>
          )}
        </div>
      </ModalShell>

      <ModalShell open={!!citationSource} title="Source citation" onClose={() => setCitationSource(null)}>
        {citationSource ? (
          <div className="citation-stack">
            <div className="citation-meta">
              <strong>{citationSource.document || "Source"}</strong>
              <span>score: {Number(citationSource.score || 0).toFixed(3)}</span>
              <span>page: {citationSource.page ?? "-"}</span>
              <span>chunk: {citationSource.chunk ?? "-"}</span>
            </div>
            <div className="citation-body">{citationSource.snippet || "No snippet was returned."}</div>
          </div>
        ) : null}
      </ModalShell>
    </div>
  );
}
