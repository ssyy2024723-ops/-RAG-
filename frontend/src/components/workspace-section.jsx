"use client";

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
            <p className="eyebrow">Knowledge Workspace</p>
            <h3>Chat across selected documents</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onOpenDocPicker}>
              Select docs
            </button>
            <button className="button button-secondary" type="button" onClick={onRefreshDocuments}>
              Refresh docs
            </button>
            <button className="button button-secondary" type="button" onClick={onClearSession}>
              Clear chat
            </button>
          </div>
        </div>

        <div className="selected-docs-strip">
          {selectedDocuments.length ? (
            selectedDocuments.map((document) => (
              <div key={document.id} className="doc-chip">
                <span>{document.name}</span>
                <small>{document.current_indexing_type || document.file_type}</small>
              </div>
            ))
          ) : (
            <div className="empty-inline">
              No ready documents are attached to this session yet.
            </div>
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
              Ask a question after selecting one or more ready documents. The answer panel keeps the
              conversation history for the current session.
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
            placeholder="Ask a question about the selected documents. Press Ctrl/Cmd + Enter to send."
          />

          <div className="composer-actions">
            <div className="hint-text">{activeSession.messages.length} messages in this session</div>
            <button
              className="button button-primary"
              type="button"
              onClick={onSubmitChat}
              disabled={chatBusy}
            >
              {chatBusy ? "Submitting..." : "Send question"}
            </button>
          </div>
        </div>
      </article>

      <article className={`panel-card graph-card ${graphOpen ? "is-open" : "is-collapsed"}`}>
        <div className="panel-row">
          <div>
            <p className="eyebrow">Knowledge Graph</p>
            <h3>Entity graph for the current context</h3>
          </div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={onToggleGraph}>
              {graphOpen ? "Collapse" : "Expand"}
            </button>
            <button className="button button-secondary" type="button" onClick={onLoadGraph} disabled={graphBusy}>
              {graphBusy ? "Loading..." : "Load graph"}
            </button>
            <button className="button button-secondary" type="button" onClick={onExportGraph}>
              Export JSON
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
                placeholder="Search an entity or relation in the current graph scope"
              />
              <button className="button button-primary" type="button" onClick={onSearchGraph} disabled={graphBusy}>
                Search
              </button>
            </div>

            <FeedbackBanner notice={graphNotice} />

            <div className="graph-layout">
              <div className="graph-stage-panel">
                <GraphCanvas
                  graph={graphData}
                  activeNodeId={graphSelectedNodeId}
                  onNodeSelect={onSelectGraphNode}
                  emptyMessage="Load a graph for the selected document set to explore nodes and relations."
                />
              </div>

              <aside className="graph-detail-panel">
                <div className="detail-block">
                  <h4>Selected node</h4>
                  {selectedGraphNode ? (
                    <>
                      <strong>{selectedGraphNode.label}</strong>
                      <div className="meta-cluster">
                        <StatusPill tone="info">{selectedGraphNode.type}</StatusPill>
                        <StatusPill tone="neutral">
                          mentions {selectedGraphNode.mention_count || 0}
                        </StatusPill>
                        <StatusPill tone="neutral">
                          chunks {selectedGraphNode.chunk_count || 0}
                        </StatusPill>
                      </div>
                      <p>{selectedGraphNode.description || "No description is available for this node."}</p>
                    </>
                  ) : (
                    <div className="empty-inline">Select a node to inspect its details.</div>
                  )}
                </div>

                <div className="detail-block">
                  <h4>Aliases</h4>
                  <div className="tag-list">
                    {selectedGraphNode?.aliases?.length ? (
                      selectedGraphNode.aliases.map((alias) => (
                        <span key={alias} className="tag">
                          {alias}
                        </span>
                      ))
                    ) : (
                      <div className="empty-inline">No aliases available.</div>
                    )}
                  </div>
                </div>

                <div className="detail-block">
                  <h4>Connected edges</h4>
                  <div className="mini-list">
                    {selectedGraphEdges.length ? (
                      selectedGraphEdges.slice(0, 8).map((edge, index) => (
                        <div key={`${edge.source}-${edge.target}-${index}`} className="mini-list-item">
                          <strong>{edge.display_label || edge.label}</strong>
                          <span>
                            {edge.source} to {edge.target}
                          </span>
                        </div>
                      ))
                    ) : (
                      <div className="empty-inline">No edge details for this node yet.</div>
                    )}
                  </div>
                </div>

                <div className="detail-block">
                  <h4>Search results</h4>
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
                            {item.type} with score {Number(item.score || 0).toFixed(3)}
                          </span>
                        </button>
                      ))
                    ) : (
                      <div className="empty-inline">Search results will appear here.</div>
                    )}
                  </div>
                </div>
              </aside>
            </div>
          </>
        ) : (
          <div className="empty-block">
            Keep the graph collapsed until you need entity context, then expand it to inspect the
            latest graph for this session or focused document.
          </div>
        )}
      </article>
    </section>
  );
}
