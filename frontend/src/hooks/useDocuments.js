"use client";

import { useEffect, useState } from "react";
import { get, post, del } from "../lib/apiClient";
import {
  createNotice,
  extractDocumentItems,
  filterDocuments,
  sortDocuments,
  getDocumentStatus,
  formatIndexingMode,
  normalizeText
} from "../lib/dashboard";

export default function useDocuments(auth, apiBase) {
  const [documents, setDocuments] = useState([]);
  const [documentsLoaded, setDocumentsLoaded] = useState(false);
  const [documentsBusy, setDocumentsBusy] = useState(false);
  const [documentsError, setDocumentsError] = useState("");
  const [documentNotice, setDocumentNotice] = useState(
    createNotice("上传文件后即可创建新的处理任务。")
  );
  const [librarySearch, setLibrarySearch] = useState("");
  const [libraryStatusFilter, setLibraryStatusFilter] = useState("all");
  const [workspaceDocSearch, setWorkspaceDocSearch] = useState("");
  const [workspaceDocStatusFilter, setWorkspaceDocStatusFilter] = useState("all");
  const [ragFiles, setRagFiles] = useState([]);
  const [lightragFiles, setLightragFiles] = useState([]);

  const readyDocuments = documents.filter((document) => getDocumentStatus(document) === "ready");
  const filteredDocuments = filterDocuments(documents, librarySearch, libraryStatusFilter);
  const processingSignature = documents
    .map((document) => `${document.id}:${getDocumentStatus(document)}:${document.latest_job?.id || ""}`)
    .join("|");

  useEffect(() => {
    if (!documents.some((document) => ["queued", "processing"].includes(getDocumentStatus(document)))) return;
    const timer = window.setTimeout(() => {
      void loadDocuments(true);
    }, 4500);
    return () => window.clearTimeout(timer);
  }, [processingSignature]);

  async function loadDocuments(silent = false) {
    if (!silent) {
      setDocumentsBusy(true);
      setDocumentNotice(createNotice("正在加载文档库..."));
    }

    try {
      const data = await get(apiBase, '/documents', { auth });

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

  async function queueUploadedItems(items, mode) {
    const failures = [];

    for (const item of items) {
      try {
        await post(apiBase, `/documents/${encodeURIComponent(item.id)}/process?indexing_type=${encodeURIComponent(mode)}`, {}, { auth });
      } catch (error) {
        failures.push(`${item.name}: ${error.message}`);
      }
    }

    return failures;
  }

  async function handleUpload(mode, parser = "docling", documentTypeId = "") {
    const modeLabel = formatIndexingMode(mode);

    const files = mode === "rag" ? ragFiles : lightragFiles;
    if (!files.length) {
      setDocumentNotice(createNotice("请先选择一个或多个文件再上传。", "warning"));
      return;
    }

    const formData = new FormData();
    files.forEach((file) => formData.append("files", file));
    formData.append("indexing_type", mode);
    formData.append("parser", parser);
    if (documentTypeId) {
      formData.append("document_type_id", documentTypeId);
    }

    setDocumentNotice(createNotice(`正在上传 ${files.length} 个文件到 ${modeLabel}...`));

    try {
      const data = await post(apiBase, '/documents/upload', formData, { auth });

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

    setDocumentNotice(createNotice(`正在提交 ${modeLabel} 处理任务...`));

    try {
      await post(apiBase, `/documents/${encodeURIComponent(documentId)}/process?indexing_type=${encodeURIComponent(mode)}`, {}, { auth });

      await loadDocuments(true);
      setDocumentNotice(createNotice("处理任务已成功加入队列。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`提交处理任务失败：${error.message}`, "error"));
    }
  }

  async function handleRetryDocument(documentId, jobId) {
    try {
      await post(apiBase, `/documents/${encodeURIComponent(documentId)}/jobs/${encodeURIComponent(jobId)}/retry`, {}, { auth });

      await loadDocuments(true);
      setDocumentNotice(createNotice("重试任务已成功加入队列。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`重试失败：${error.message}`, "error"));
    }
  }

  async function handleCancelJob(jobId) {
    try {
      await post(apiBase, `/documents/jobs/${encodeURIComponent(jobId)}/cancel`, {}, { auth });

      await loadDocuments(true);
      setDocumentNotice(createNotice("处理任务已取消。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`取消失败：${error.message}`, "error"));
    }
  }

  async function handleDeleteDocument(documentId) {
    try {
      await del(apiBase, `/documents/${encodeURIComponent(documentId)}`, { auth });

      await loadDocuments(true);
      setDocumentNotice(createNotice("文档已删除。", "success"));
    } catch (error) {
      setDocumentNotice(createNotice(`删除失败：${error.message}`, "error"));
    }
  }

  return {
    documents,
    setDocuments,
    documentsLoaded,
    documentsBusy,
    documentsError,
    documentNotice,
    setDocumentNotice,
    librarySearch,
    setLibrarySearch,
    libraryStatusFilter,
    setLibraryStatusFilter,
    workspaceDocSearch,
    setWorkspaceDocSearch,
    workspaceDocStatusFilter,
    setWorkspaceDocStatusFilter,
    ragFiles,
    setRagFiles,
    lightragFiles,
    setLightragFiles,
    loadDocuments,
    handleUpload,
    handleProcessDocument,
    handleRetryDocument,
    handleCancelJob,
    handleDeleteDocument,
    readyDocuments,
    filteredDocuments,
    processingSignature
  };
}
