"use client";

import { useState } from "react";
import { get, put } from "../lib/apiClient";
import {
  DEFAULT_SETTINGS,
  normalizeSettings,
  sanitizeSettingsForStorage,
  buildRemoteSettingsPayload,
  createNotice,
  readStoredJson,
  writeStoredJson,
  STORAGE_KEYS,
  normalizeText
} from "../lib/dashboard";

export default function useSettings(auth) {
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [settingsNotice, setSettingsNotice] = useState(
    createNotice("可以先自由保存本地设置，确认后再同步到后端。")
  );
  const [apiStatusText, setApiStatusText] = useState("尚未检查。");
  const [remoteSettingsPreview, setRemoteSettingsPreview] = useState(
    "加载远端设置后，可在这里查看当前后端快照。"
  );

  const apiBase = normalizeText(settings.apiBase || DEFAULT_SETTINGS.apiBase).replace(/\/+$/, "");

  function applyRemoteSettings(data) {
    const remote = normalizeSettings(data || {});
    setSettings((current) => ({
      ...current,
      ...remote
    }));
  }

  function updateSetting(key, value) {
    setSettings((current) => normalizeSettings({ ...current, [key]: value }));
  }

  async function handlePingApi() {
    setApiStatusText("正在检查后端 API...");

    try {
      const data = await get(apiBase, '/settings/models', { auth });

      setApiStatusText(`连接正常，当前 LLM：${data?.llm_model || settings.llmModel}`);
      setSettingsNotice(createNotice("后端 API 可正常访问。", "success"));
    } catch (error) {
      setApiStatusText(`连接失败：${error.message}`);
      setSettingsNotice(createNotice(`后端 API 检查失败：${error.message}`, "error"));
    }
  }

  function handleSaveLocalSettings() {
    writeStoredJson(STORAGE_KEYS.settings, sanitizeSettingsForStorage(settings));
    setSettingsNotice(createNotice("本地设置已保存。", "success"));
  }

  async function handleSyncRemoteSettings() {
    setSettingsNotice(createNotice("正在把本地设置同步到后端..."));

    try {
      const data = await put(apiBase, '/settings/models', buildRemoteSettingsPayload(settings), { auth });

      applyRemoteSettings(data);
      setRemoteSettingsPreview(JSON.stringify(data, null, 2));
      setSettingsNotice(createNotice("远端设置同步成功。", "success"));
    } catch (error) {
      setSettingsNotice(createNotice(`远端同步失败：${error.message}`, "error"));
    }
  }

  async function loadRemoteSettings(silent = false, authState = auth) {
    if (!silent) setSettingsNotice(createNotice("正在加载远端运行设置..."));

    try {
      const data = await get(apiBase, '/settings/models', { auth: authState });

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

  return {
    settings,
    updateSetting,
    settingsNotice,
    setSettingsNotice,
    apiStatusText,
    remoteSettingsPreview,
    setRemoteSettingsPreview,
    handlePingApi,
    handleSaveLocalSettings,
    handleSyncRemoteSettings,
    loadRemoteSettings,
    applyRemoteSettings,
    apiBase
  };
}
