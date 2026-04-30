"use client";

import {
  formatGraphType,
  formatShortDate,
} from "../lib/dashboard";
import GraphCanvas from "./graph-canvas";
import { DrawerShell, FeedbackBanner, MessageCard, StatusPill } from "./ui-kit";

function GraphInspector({
  graphSearch,
  setGraphSearch,
  onSearchGraph,
  graphBusy,
  graphNotice,
  onLoadGraph,
  onExportGraph,
  graphData,
  graphSelectedNodeId,
  onSelectGraphNode,
  selectedGraphNode,
  selectedGraphEdges,
  graphSearchResults,
  onOpenSearchResult
}) {
  return (
    <div className="workspace-rail graph-rail">
      <div className="workspace-rail-header">
        <div>
          <p className="eyebrow">图谱检查器</p>
          <h3>实体关系与上下文</h3>
        </div>
        <div className="action-row">
          <button className="button button-secondary" type="button" onClick={onLoadGraph} disabled={graphBusy}>
            {graphBusy ? "加载中..." : "加载图谱"}
          </button>
          <button className="button button-secondary" type="button" onClick={onExportGraph}>
            导出
          </button>
        </div>
      </div>

      <div className="search-row">
        <input
          type="text"
          value={graphSearch}
          onChange={(event) => setGraphSearch(event.target.value)}
          placeholder="搜索实体、关系或图谱线索"
        />
        <button className="button button-primary" type="button" onClick={onSearchGraph} disabled={graphBusy}>
          搜索
        </button>
      </div>

      <FeedbackBanner notice={graphNotice} />

      <div className="graph-inspector-stage">
        <div className="graph-stage-panel">
          <GraphCanvas
            graph={graphData}
            activeNodeId={graphSelectedNodeId}
            onNodeSelect={onSelectGraphNode}
            emptyMessage="当前还没有图谱数据。选择文档后点击“加载图谱”即可开始查看。"
          />
        </div>
      </div>

      <div className="graph-detail-panel">
        <div className="detail-block">
          <h4>当前节点</h4>
          {selectedGraphNode ? (
            <>
              <strong>{selectedGraphNode.label}</strong>
              <div className="meta-cluster">
                <StatusPill tone="info">{formatGraphType(selectedGraphNode.type)}</StatusPill>
                <StatusPill tone="neutral">提及 {selectedGraphNode.mention_count || 0}</StatusPill>
                <StatusPill tone="neutral">片段 {selectedGraphNode.chunk_count || 0}</StatusPill>
              </div>
              <p>{selectedGraphNode.description || "当前节点暂无描述信息。"}</p>
            </>
          ) : (
            <div className="empty-inline">图谱加载后，点击节点可查看详细信息。</div>
          )}
        </div>

        <div className="detail-block">
          <h4>别名</h4>
          <div className="tag-list">
            {selectedGraphNode?.aliases?.length ? (
              selectedGraphNode.aliases.map((alias) => (
                <span key={alias} className="tag">
                  {alias}
                </span>
              ))
            ) : (
              <div className="empty-inline">暂无别名。</div>
            )}
          </div>
        </div>

        <div className="detail-block">
          <h4>关联边</h4>
          <div className="mini-list">
            {selectedGraphEdges.length ? (
              selectedGraphEdges.slice(0, 8).map((edge, index) => (
                <div key={`${edge.source}-${edge.target}-${index}`} className="mini-list-item">
                  <strong>{edge.display_label || edge.label}</strong>
                  <span>
                    {edge.source} {" -> "} {edge.target}
                  </span>
                </div>
              ))
            ) : (
              <div className="empty-inline">当前节点还没有可展示的关联边。</div>
            )}
          </div>
        </div>

        <div className="detail-block">
          <h4>搜索结果</h4>
          <div className="mini-list">
            {graphSearchResults.length ? (
              graphSearchResults.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className="mini-list-item"
                  onClick={() => onOpenSearchResult(item)}
                >
                  <strong>{item.name}</strong>
                  <span>
                    {formatGraphType(item.type)}，相关度 {Number(item.score || 0).toFixed(3)}
                  </span>
                </button>
              ))
            ) : (
              <div className="empty-inline">搜索结果会显示在这里。</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function WorkspaceSection({
  sessions,
  activeSessionId,
  onSelectSession,
  onCreateSession,
  onDeleteSession,
  activeSession,
  workspaceNotice,
  onClearSession,
  question,
  setQuestion,
  chatBusy,
  onSubmitChat,
  graphBusy,
  graphNotice,
  onLoadGraph,
  onExportGraph,
  graphSearch,
  setGraphSearch,
  onSearchGraph,
  graphData,
  graphSelectedNodeId,
  onSelectGraphNode,
  selectedGraphNode,
  selectedGraphEdges,
  graphSearchResults,
  onOpenSource,
  onOpenSearchResult,
  mobilePanel,
  onOpenMobilePanel,
  onCloseMobilePanel
}) {
  const graphInspector = (
    <GraphInspector
      graphSearch={graphSearch}
      setGraphSearch={setGraphSearch}
      onSearchGraph={onSearchGraph}
      graphBusy={graphBusy}
      graphNotice={graphNotice}
      onLoadGraph={onLoadGraph}
      onExportGraph={onExportGraph}
      graphData={graphData}
      graphSelectedNodeId={graphSelectedNodeId}
      onSelectGraphNode={onSelectGraphNode}
      selectedGraphNode={selectedGraphNode}
      selectedGraphEdges={selectedGraphEdges}
      graphSearchResults={graphSearchResults}
      onOpenSearchResult={onOpenSearchResult}
    />
  );

  return (
    <>
      <div className="workspace-mobile-tools">
        <button className="button button-secondary" type="button" onClick={() => onOpenMobilePanel("graph")}>
          图谱检查器
        </button>
      </div>

      <section className="workspace-grid">
        <section className="workspace-column workspace-center-column">
          <div className="session-toolbar">
            <div>
              <p className="eyebrow">会话主舞台</p>
              <h3>围绕当前上下文进行问答</h3>
            </div>
            <div className="action-row">
              <button
                className="button button-secondary"
                type="button"
                onClick={onClearSession}
                disabled={!sessions.length}
              >
                清空会话
              </button>
              <button className="button button-primary" type="button" onClick={onCreateSession}>
                新建会话
              </button>
            </div>
          </div>

          {sessions.length ? (
            <div className="session-pill-row">
              {sessions.map((session) => (
                <div
                  key={session.id}
                  className={`session-pill ${session.id === activeSessionId ? "is-active" : ""}`}
                >
                  <button
                    type="button"
                    className="session-pill-inner"
                    onClick={() => onSelectSession(session.id)}
                  >
                    <strong>{session.title}</strong>
                    <span>{session.messages.length} 条消息</span>
                    <small>{formatShortDate(session.createdAt)}</small>
                  </button>
                  <button
                    type="button"
                    className="session-pill-remove"
                    aria-label="删除会话"
                    title="删除会话"
                    onClick={(event) => {
                      event.stopPropagation();
                      onDeleteSession(session.id);
                    }}
                  >
                    &times;
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-block session-empty-hint">
              <p>暂无会话，请新建一个开始。</p>
              <button className="button button-primary" type="button" onClick={onCreateSession}>
                新建会话
              </button>
            </div>
          )}

          <FeedbackBanner notice={workspaceNotice} />

          <div className="chat-stage">
            <div className="chat-thread">
              {activeSession?.messages?.length ? (
                activeSession.messages.map((message) => (
                  <MessageCard key={message.id} message={message} onOpenSource={onOpenSource} />
                ))
              ) : sessions.length ? (
                <div className="empty-block">先在左侧选择文档，再在这里开始问答。当前会话的所有消息都会保存在这里。</div>
              ) : (
                <div className="empty-block">请先新建一个会话，再开始问答。</div>
              )}
            </div>

            <div className="composer-shell">
              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                    event.preventDefault();
                    void onSubmitChat();
                  }
                }}
                placeholder="请输入关于当前文档范围的问题，按 Ctrl/Cmd + Enter 发送。"
              />

              <div className="composer-actions">
                <div className="hint-text">当前会话共 {activeSession?.messages?.length || 0} 条消息</div>
                <button
                  className="button button-primary"
                  type="button"
                  onClick={onSubmitChat}
                  disabled={chatBusy || !sessions.length}
                >
                  {chatBusy ? "提交中..." : "发送问题"}
                </button>
              </div>
            </div>
          </div>
        </section>

        <aside className="workspace-column workspace-graph-column">{graphInspector}</aside>
      </section>

      <DrawerShell
        open={mobilePanel === "graph"}
        title="图谱检查器"
        side="right"
        width="medium"
        onClose={onCloseMobilePanel}
      >
        {graphInspector}
      </DrawerShell>
    </>
  );
}
