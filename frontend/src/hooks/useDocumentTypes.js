"use client";

import { useCallback, useEffect, useState } from "react";
import { get, post, put, del } from "../lib/apiClient";
import { createNotice, normalizeText } from "../lib/dashboard";

export default function useDocumentTypes(auth, apiBase) {
  const [documentTypes, setDocumentTypes] = useState([]);
  const [documentTypesLoaded, setDocumentTypesLoaded] = useState(false);
  const [documentTypesBusy, setDocumentTypesBusy] = useState(false);
  const [documentTypesError, setDocumentTypesError] = useState("");
  const [documentTypesNotice, setDocumentTypesNotice] = useState(createNotice(""));

  const loadDocumentTypes = useCallback(async (silent = false) => {
    if (!silent) {
      setDocumentTypesBusy(true);
    }

    try {
      const data = await get(apiBase, "/document-types", { auth });
      const items = Array.isArray(data?.items) ? data.items : [];
      setDocumentTypes(items);
      setDocumentTypesLoaded(true);
      setDocumentTypesError("");
      if (!silent) {
        setDocumentTypesNotice(createNotice(`已加载 ${items.length} 个文档类型。`, "success"));
      }
    } catch (error) {
      setDocumentTypesLoaded(true);
      setDocumentTypesError(error.message);
      if (!silent) {
        setDocumentTypesNotice(createNotice(`加载文档类型失败：${error.message}`, "error"));
      }
    } finally {
      setDocumentTypesBusy(false);
    }
  }, [auth, apiBase]);

  const createDocumentType = useCallback(async (name, description = "") => {
    setDocumentTypesNotice(createNotice("正在创建文档类型..."));
    try {
      await post(apiBase, "/document-types", {
        name: normalizeText(name),
        description: normalizeText(description) || null,
      }, { auth });
      await loadDocumentTypes(true);
      setDocumentTypesNotice(createNotice("文档类型已创建。", "success"));
      return true;
    } catch (error) {
      setDocumentTypesNotice(createNotice(`创建失败：${error.message}`, "error"));
      return false;
    }
  }, [auth, apiBase, loadDocumentTypes]);

  const updateDocumentType = useCallback(async (typeId, name, description = "") => {
    setDocumentTypesNotice(createNotice("正在更新文档类型..."));
    try {
      await put(apiBase, `/document-types/${encodeURIComponent(typeId)}`, {
        name: normalizeText(name),
        description: normalizeText(description) || null,
      }, { auth });
      await loadDocumentTypes(true);
      setDocumentTypesNotice(createNotice("文档类型已更新。", "success"));
      return true;
    } catch (error) {
      setDocumentTypesNotice(createNotice(`更新失败：${error.message}`, "error"));
      return false;
    }
  }, [auth, apiBase, loadDocumentTypes]);

  const deleteDocumentType = useCallback(async (typeId) => {
    setDocumentTypesNotice(createNotice("正在删除文档类型..."));
    try {
      await del(apiBase, `/document-types/${encodeURIComponent(typeId)}`, { auth });
      await loadDocumentTypes(true);
      setDocumentTypesNotice(createNotice("文档类型已删除。", "success"));
      return true;
    } catch (error) {
      setDocumentTypesNotice(createNotice(`删除失败：${error.message}`, "error"));
      return false;
    }
  }, [auth, apiBase, loadDocumentTypes]);

  return {
    documentTypes,
    documentTypesLoaded,
    documentTypesBusy,
    documentTypesError,
    documentTypesNotice,
    setDocumentTypesNotice,
    loadDocumentTypes,
    createDocumentType,
    updateDocumentType,
    deleteDocumentType,
  };
}
