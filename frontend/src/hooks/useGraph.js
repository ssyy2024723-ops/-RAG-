"use client";

import { useEffect, useState } from "react";
import { get } from "../lib/apiClient";
import {
  normalizeGraphData,
  createNotice,
  normalizeText
} from "../lib/dashboard";

export default function useGraph(apiBase, auth, settings, activeSession, readyDocuments, initialGraphContext) {
  const [graphBusy, setGraphBusy] = useState(false);
  const [graphNotice, setGraphNotice] = useState(
    createNotice("需要实体上下文时，可为当前文档范围加载知识图谱。")
  );
  const [graphData, setGraphData] = useState(null);
  const [graphSelectedNodeId, setGraphSelectedNodeId] = useState("");
  const [graphContext, setGraphContext] = useState(
    initialGraphContext || { documentId: "", focusEntityId: "" }
  );
  const [graphSearch, setGraphSearch] = useState("");
  const [graphSearchResults, setGraphSearchResults] = useState([]);
  const [citationSource, setCitationSource] = useState(null);

  const selectedGraphNode =
    graphData?.nodes?.find((node) => node.id === graphSelectedNodeId) || graphData?.nodes?.[0] || null;
  const selectedGraphEdges =
    graphData?.edges?.filter(
      (edge) => edge.source === selectedGraphNode?.id || edge.target === selectedGraphNode?.id
    ) || [];

  useEffect(() => {
    if (!graphData?.nodes?.length) return;
    if (graphData.nodes.some((node) => node.id === graphSelectedNodeId)) return;
    setGraphSelectedNodeId(graphData.focus_entity_id || graphData.nodes[0]?.id || "");
  }, [graphData, graphSelectedNodeId]);

  function resolveGraphDocumentId(preferred) {
    return (
      normalizeText(preferred) ||
      graphContext.documentId ||
      activeSession?.selectedDocumentIds?.[0] ||
      readyDocuments[0]?.id ||
      ""
    );
  }

  async function loadGraph(context) {
    setGraphBusy(true);
    setGraphNotice(createNotice("正在加载图谱..."));

    try {
      const documentId = resolveGraphDocumentId(context?.documentId);
      const focusEntityId = normalizeText(context?.focusEntityId);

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

      const data = await get(apiBase, `/kg/graph?${params.toString()}`, { auth });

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

      const data = await get(apiBase, `/kg/search?${params.toString()}`, { auth });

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

  return {
    graphBusy,
    graphNotice,
    graphData,
    setGraphData,
    graphSelectedNodeId,
    setGraphSelectedNodeId,
    graphContext,
    setGraphContext,
    graphSearch,
    setGraphSearch,
    graphSearchResults,
    citationSource,
    setCitationSource,
    loadGraph,
    handleSearchGraph,
    selectedGraphNode,
    selectedGraphEdges
  };
}
