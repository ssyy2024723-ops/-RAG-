"use client";

import { formatGraphType, formatIndexingMode } from "../lib/dashboard";
import GraphCanvas from "./graph-canvas";
import { FeedbackBanner, MessageCard, StatusPill } from "./ui-kit";

export default function WorkspaceSection({
  activeSession,
  selectedDocuments,
  workspaceNotice,
  onOpenDocPicker,
  onRefreshDocuments,
  onClearSession,
  question,
  setQuestion,
  chatBusy,
  onSubmitChat,
  graphOpen,
  onToggleGraph,
  onLoadGraph,
  onExportGraph,
  graphSearch,
  setGraphSearch,
  onSearchGraph,
  graphBusy,
  graphNotice,
  graphData,
  graphSelectedNodeId,
  onSelectGraphNode,
  selectedGraphNode,
  selectedGraphEdges,
  graphSearchResults,
  onOpenSource,
  onOpenSearchResult
}) {
  return (
    <section className="workspace-grid">
      <article className="panel-card chat-card">
        <div className="panel-row">
          <div>
            <p className="eyebrow">知识工作台</p>
            <h3>围绕已选文档进行问答</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onOpenDocPicker}>
              选择文档
            </button>
            <button className="button button-secondary" type="button" onClick={onRefreshDocuments}>
              刷新文档
            </button>
            <button className="button button-secondary" type="button" onClick={onClearSession}>
              清空对话
            </button>
          </div>
        </div>

        <div className="selected-docs-strip">
          {selectedDocuments.length ? (
            selectedDocuments.map((document) => (
              <div key={document.id} className="doc-chip">
                <span>{document.name}</span>
                <small>
                  {formatIndexingMode(document.current_indexing_type) !== "-"
                    ? formatIndexingMode(document.current_indexing_type)
                    : document.file_type.toUpperCase()}
                </small>
              </div>
            ))
          ) : (
            <div className="empty-inline">当前会话还没有关联可用文档。</div>
          )}
        </div>

        <FeedbackBanner notice={workspaceNotice} />

        <div className="chat-thread">
          {activeSession.messages.length ? (
            activeSession.messages.map((message) => (
              <MessageCard key={message.id} message={message} onOpenSource={onOpenSource} />
            ))
          ) : (
            <div className="empty-block">
              先选择一个或多个可用文档，再发起提问。这里会保留当前会话的完整问答记录。
            </div>
          )}
        </div>

        <div className="composer-card">
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={(event) => {
              if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
                event.preventDefault();
                void onSubmitChat();
              }
            }}
            placeholder="请输入关于所选文档的问题，按 Ctrl/Cmd + Enter 发送。"
          />

          <div className="composer-actions">
            <div className="hint-text">当前会话共 {activeSession.messages.length} 条消息</div>
            <button
              className="button button-primary"
              type="button"
              onClick={onSubmitChat}
              disabled={chatBusy}
            >
              {chatBusy ? "提交中..." : "发送问题"}
            </button>
          </div>
        </div>
      </article>

      <article className={`panel-card graph-card ${graphOpen ? "is-open" : "is-collapsed"}`}>
        <div className="panel-row">
          <div>
            <p className="eyebrow">知识图谱</p>
            <h3>查看当前上下文的实体关系图</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onToggleGraph}>
              {graphOpen ? "收起" : "展开"}
            </button>
            <button className="button button-secondary" type="button" onClick={onLoadGraph} disabled={graphBusy}>
              {graphBusy ? "加载中..." : "加载图谱"}
            </button>
            <button className="button button-secondary" type="button" onClick={onExportGraph}>
              导出 JSON
            </button>
          </div>
        </div>

        {graphOpen ? (
          <>
            <div className="search-row">
              <input
                type="text"
                value={graphSearch}
                onChange={(event) => setGraphSearch(event.target.value)}
                placeholder="搜索当前图谱范围内的实体或关系"
              />
              <button className="button button-primary" type="button" onClick={onSearchGraph} disabled={graphBusy}>
                搜索
              </button>
            </div>

            <FeedbackBanner notice={graphNotice} />

            <div className="graph-layout">
              <div className="graph-stage-panel">
                <GraphCanvas
                  graph={graphData}
                  activeNodeId={graphSelectedNodeId}
                  onNodeSelect={onSelectGraphNode}
                  emptyMessage="请先为当前选中文档加载图谱，再查看节点和关系。"
                />
              </div>

              <aside className="graph-detail-panel">
                <div className="detail-block">
                  <h4>当前节点</h4>
                  {selectedGraphNode ? (
                    <>
                      <strong>{selectedGraphNode.label}</strong>
                      <div className="meta-cluster">
                        <StatusPill tone="info">{formatGraphType(selectedGraphNode.type)}</StatusPill>
                        <StatusPill tone="neutral">
                          提及 {selectedGraphNode.mention_count || 0}
                        </StatusPill>
                        <StatusPill tone="neutral">
                          片段 {selectedGraphNode.chunk_count || 0}
                        </StatusPill>
                      </div>
                      <p>{selectedGraphNode.description || "当前节点暂无描述信息。"}</p>
                    </>
                  ) : (
                    <div className="empty-inline">请选择一个节点查看详细信息。</div>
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
              </aside>
            </div>
          </>
        ) : (
          <div className="empty-block">
            暂时不需要图谱时可以保持收起，需要实体上下文时再展开查看当前会话或聚焦文档的最新图谱。
          </div>
        )}
      </article>
    </section>
  );
}
