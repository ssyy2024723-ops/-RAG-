"use client";

import { useDeferredValue, useState } from "react";
import DocumentsSection from "./documents-section";
import SettingsSection from "./settings-section";
import WorkspaceSection from "./workspace-section";
import { DrawerShell, FeedbackBanner, ModalShell, StatusPill } from "./ui-kit";
import { useAppContext } from "../context/AppContext";
import {
  createNotice,
  downloadJson,
  filterDocuments,
  getDocumentStatus,
  summarizeRole,
} from "../lib/dashboard";

interface AppShellProps {
  initialDrawer?: string;
  startGraphOpen?: boolean;
}

export default function AppShell({ initialDrawer, startGraphOpen }: AppShellProps = {}) {
  const {
    auth, adminEnabled, authModalOpen, setAuthModalOpen,
    accountPopoverOpen, setAccountPopoverOpen,
    accountInitial, accountName, accountExpiryText,
    authNotice, authForm, setAuthForm, authBusy,
    handleLoginSubmit, handleLogout,
    settings, updateSetting, settingsNotice, apiStatusText,
    loadRemoteSettings, handlePingApi, handleSaveLocalSettings,
    handleSyncRemoteSettings, remoteSettingsPreview,
    documents, readyDocuments, documentsBusy, documentNotice,
    documentsError, documentsLoaded, librarySearch, setLibrarySearch,
    libraryStatusFilter, setLibraryStatusFilter, filteredDocuments, ragFiles, lightragFiles,
    setRagFiles, setLightragFiles, handleUpload,
    handleProcessDocument, handleRetryDocument, handleCancelJob,
    handleDeleteDocument, loadDocuments,
    sessions, activeSessionId, activeSession, selectedDocumentIds,
    handleSelectSession, handleCreateSession, handleDeleteSession,
    handleToggleSessionDocument, handleSelectVisibleReadyDocuments,
    handleClearSelectedDocuments, updateActiveSession,
    question, chatBusy, workspaceNotice, setQuestion,
    handleSubmitChat, setWorkspaceNotice,
    graphBusy, graphNotice, graphData, setGraphData,
    graphSelectedNodeId, setGraphSelectedNodeId,
    graphSearch, setGraphSearch, handleSearchGraph,
    citationSource, setCitationSource,
    loadGraph, handleSearchGraph: searchGraph,
    selectedGraphNode, selectedGraphEdges, graphSearchResults,
    setGraphNotice,
  } = useAppContext();

  const [activeDrawer, setActiveDrawer] = useState(initialDrawer || "");
  const [mobilePanel, setMobilePanel] = useState("");
  const [workspaceDocSearch, setWorkspaceDocSearch] = useState("");
  const [workspaceDocStatusFilter, setWorkspaceDocStatusFilter] = useState("all");

  const deferredWorkspaceDocSearch = useDeferredValue(workspaceDocSearch);
  const selectedDocuments = readyDocuments.filter((d) =>
    selectedDocumentIds.includes(d.id)
  );

  const workspaceQuickDocuments = filterDocuments(
    documents,
    deferredWorkspaceDocSearch,
    workspaceDocStatusFilter
  ).slice(0, 8);

  const currentModuleLabel =
    activeDrawer === "documents"
      ? "文档库"
      : activeDrawer === "settings"
      ? "运行设置"
      : "统一工作台";

  function openDrawer(drawer) {
    setAccountPopoverOpen(false);
    setMobilePanel("");
    setActiveDrawer((current) => (current === drawer ? "" : drawer));
  }

  function closeDrawer() {
    setActiveDrawer("");
  }

  function handleClearSession() {
    updateActiveSession((s) => ({ ...s, messages: [] }));
  }

  function handleOpenSource(source) {
    setCitationSource(source);
  }

  function handleOpenSearchResult(item) {
    loadGraph({
      loadFromApi: true,
      focusDocumentId: item.document_id,
      focusEntityId: item.id,
    });
  }

  return (
    <div className="dashboard-app">
      <div className="dashboard-shell">
        <header className="dashboard-topbar">
          <div className="toolbar-brand">
            <div className="brand-mark">EKG</div>
            <div>
              <p className="eyebrow">企业级知识图谱</p>
              <h1 className="toolbar-title">统一工作台</h1>
              <p className="toolbar-subtitle">当前模块：{currentModuleLabel}</p>
            </div>
          </div>

          <div className="toolbar-actions">
            {adminEnabled ? (
              <>
                <button
                  className={`toolbar-button ${activeDrawer === "documents" ? "is-active" : ""}`}
                  type="button"
                  onClick={() => openDrawer("documents")}
                >
                  文档库
                </button>
                <button
                  className={`toolbar-button ${activeDrawer === "settings" ? "is-active" : ""}`}
                  type="button"
                  onClick={() => openDrawer("settings")}
                >
                  运行设置
                </button>
              </>
            ) : null}

            <div className="account-menu">
              {accountPopoverOpen ? (
                <button
                  className="account-backdrop"
                  type="button"
                  aria-label="关闭账户菜单"
                  onClick={() => setAccountPopoverOpen(false)}
                />
              ) : null}

              <button
                className="account-trigger"
                type="button"
                data-testid="account-trigger"
                aria-label={accountPopoverOpen ? "关闭账户菜单" : "打开账户菜单"}
                onClick={() => setAccountPopoverOpen((current) => !current)}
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
                      data-testid="login-button"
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
                      onClick={() =>
                        handleLogout(async () => {
                          await loadRemoteSettings(true, { accessToken: "" });
                          await loadDocuments(true);
                        })
                      }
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
          <WorkspaceSection
            sessions={sessions}
            activeSessionId={activeSessionId}
            onSelectSession={handleSelectSession}
            onCreateSession={() => {
              handleCreateSession();
              setWorkspaceNotice(createNotice("已创建新的空白会话。", "success"));
            }}
            onDeleteSession={handleDeleteSession}
            activeSession={activeSession}
            selectedDocuments={selectedDocuments}
            workspaceNotice={workspaceNotice}
            onClearSession={handleClearSession}
            quickDocuments={workspaceQuickDocuments}
            quickDocumentSearch={workspaceDocSearch}
            setQuickDocumentSearch={setWorkspaceDocSearch}
            quickDocumentStatusFilter={workspaceDocStatusFilter}
            setQuickDocumentStatusFilter={setWorkspaceDocStatusFilter}
            onToggleSessionDocument={(docId) => {
              const doc = documents.find((d) => d.id === docId);
              if (!doc) return;
              if (getDocumentStatus(doc) !== "ready") {
                setWorkspaceNotice(createNotice("只有已就绪文档才能加入当前会话。", "warning"));
                return;
              }
              handleToggleSessionDocument(docId);
            }}
            onOpenDocumentsDrawer={() => openDrawer("documents")}
            onRefreshDocuments={() => loadDocuments(false)}
            documentsBusy={documentsBusy}
            question={question}
            setQuestion={setQuestion}
            chatBusy={chatBusy}
            onSubmitChat={handleSubmitChat}
            graphBusy={graphBusy}
            graphNotice={graphNotice}
            onLoadGraph={() => loadGraph({ loadFromApi: true })}
            onExportGraph={() => {
              if (graphData?.nodes?.length || graphData?.edges?.length) {
                downloadJson("knowledge-graph.json", graphData);
              } else {
                setGraphNotice(createNotice("请先加载图谱再导出。", "warning"));
              }
            }}
            graphSearch={graphSearch}
            setGraphSearch={setGraphSearch}
            onSearchGraph={searchGraph}
            graphData={graphData}
            graphSelectedNodeId={graphSelectedNodeId}
            onSelectGraphNode={setGraphSelectedNodeId}
            selectedGraphNode={selectedGraphNode}
            selectedGraphEdges={selectedGraphEdges}
            graphSearchResults={graphSearchResults}
            onOpenSource={handleOpenSource}
            onOpenSearchResult={handleOpenSearchResult}
            mobilePanel={mobilePanel}
            onOpenMobilePanel={setMobilePanel}
            onCloseMobilePanel={() => setMobilePanel("")}
          />
        </main>
      </div>

      <DrawerShell
        open={activeDrawer === "documents"}
        title="文档库"
        side="left"
        width="wide"
        onClose={closeDrawer}
      >
        <DocumentsSection
          adminEnabled={adminEnabled}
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
          selectionEnabled
          selectedDocumentIds={selectedDocumentIds}
          selectionSessionTitle={activeSession?.title || "当前会话"}
          onToggleSelectDocument={(docId) => {
            if (getDocumentStatus(documents.find((d) => d.id === docId) || {}) !== "ready") {
              return;
            }
            handleToggleSessionDocument(docId);
          }}
          onSelectVisibleReady={() => {
            const readyIds = filteredDocuments
              .filter((d) => getDocumentStatus(d) === "ready")
              .map((d) => d.id);
            if (!readyIds.length) return;
            handleSelectVisibleReadyDocuments(readyIds);
          }}
          onClearSelectedDocuments={handleClearSelectedDocuments}
        />
      </DrawerShell>

      <DrawerShell
        open={activeDrawer === "settings"}
        title="运行设置"
        side="right"
        width="medium"
        onClose={closeDrawer}
      >
        <SettingsSection
          adminEnabled={adminEnabled}
          settings={settings}
          updateSetting={updateSetting}
          settingsNotice={settingsNotice}
          apiStatusText={apiStatusText}
          auth={auth}
          onPingApi={handlePingApi}
          onLoadRemoteSettings={() => loadRemoteSettings(false)}
          onSaveLocalSettings={handleSaveLocalSettings}
          onSyncRemoteSettings={handleSyncRemoteSettings}
          remoteSettingsPreview={remoteSettingsPreview}
        />
      </DrawerShell>

      <ModalShell open={authModalOpen} title="账户登录" onClose={() => setAuthModalOpen(false)}>
        <form
          className="modal-form"
          onSubmit={(event) =>
            handleLoginSubmit(event, async (nextAuth) => {
              await loadRemoteSettings(true, nextAuth);
              await loadDocuments(true);
            })
          }
        >
          <label className="field-block">
            <span>用户名</span>
            <input
              type="text"
              data-testid="username-input"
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
              data-testid="password-input"
              value={authForm.password}
              onChange={(event) =>
                setAuthForm((current) => ({ ...current, password: event.target.value }))
              }
              autoComplete="current-password"
            />
          </label>

          <FeedbackBanner notice={authNotice} />

          <div className="action-row action-row-end">
            <button
              className="button button-secondary"
              type="button"
              onClick={() => setAuthModalOpen(false)}
            >
              关闭
            </button>
            <button 
              className="button button-primary" 
              type="submit" 
              data-testid="login-submit"
              disabled={authBusy}
            >
              {authBusy ? "登录中..." : "登录"}
            </button>
          </div>
        </form>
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
