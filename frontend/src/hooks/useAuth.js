"use client";

import { useState, useEffect } from "react";
import { request, get, post } from "../lib/apiClient";
import {
  createNotice,
  EMPTY_AUTH,
  normalizeAuthState,
  isAdmin,
  normalizeText,
  formatDateTime,
  readStoredJson,
  writeStoredJson,
  STORAGE_KEYS
} from "../lib/dashboard";

export default function useAuth(apiBase, loadRemoteSettings, loadDocuments) {
  const [auth, setAuth] = useState(EMPTY_AUTH);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [accountPopoverOpen, setAccountPopoverOpen] = useState(false);
  const [authForm, setAuthForm] = useState({ username: "", password: "" });
  const [authBusy, setAuthBusy] = useState(false);
  const [authNotice, setAuthNotice] = useState(
    createNotice("使用管理员账户登录后，可启用上传和远端同步功能。")
  );

  const adminEnabled = isAdmin(auth);
  const accountName = auth.user?.username || "访客";
  const accountInitial = normalizeText(accountName).slice(0, 1) || "访";
  const accountExpiryText = auth.expiresAt
    ? `到期时间 ${formatDateTime(auth.expiresAt)}`
    : "当前没有有效登录会话。";

  // 初始化时从 localStorage 恢复认证状态
  useEffect(() => {
    const storedAuth = readStoredJson(STORAGE_KEYS.auth);
    if (storedAuth?.accessToken) {
      const expiresAt = new Date(storedAuth.expiresAt);
      if (expiresAt > new Date()) {
        // 未过期，恢复 auth state
        setAuth(normalizeAuthState(storedAuth));

        // 验证 token 是否仍然有效
        get(apiBase, '/auth/me', {
          auth: { accessToken: storedAuth.accessToken }
        })
          .then((data) => {
            if (data?.user) {
              setAuth((current) => normalizeAuthState({ ...current, user: data.user }));
            }
          })
          .catch(() => {
            // Token 无效，清除
            setAuth(EMPTY_AUTH);
            writeStoredJson(STORAGE_KEYS.auth, null);
          });
      } else {
        // 已过期，清除
        writeStoredJson(STORAGE_KEYS.auth, null);
      }
    }
  }, [apiBase]);

  async function refreshCurrentUser(silent = false) {
    if (!auth.accessToken) return;

    try {
      const data = await get(apiBase, '/auth/me', { auth });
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
      const data = await post(apiBase, '/auth/login', { username, password });

      const nextAuth = normalizeAuthState(data);
      setAuth(nextAuth);
      writeStoredJson(STORAGE_KEYS.auth, {
        accessToken: nextAuth.accessToken,
        expiresAt: nextAuth.expiresAt,
        user: nextAuth.user
      });
      setAuthForm({ username: "", password: "" });
      setAuthModalOpen(false);
      setAccountPopoverOpen(false);
      setAuthNotice(createNotice(`已登录为 ${data?.user?.username || username}。`, "success"));
      if (typeof loadRemoteSettings === "function") await loadRemoteSettings(true, nextAuth);
      if (typeof loadDocuments === "function") await loadDocuments(true);
    } catch (error) {
      setAuthNotice(createNotice(`登录失败：${error.message}`, "error"));
    } finally {
      setAuthBusy(false);
    }
  }

  async function handleLogout() {
    if (auth.accessToken) {
      try {
        await post(apiBase, '/auth/logout', {}, { auth });
      } catch (err) {
        console.error("登出请求失败:", err);
        // 即使 API 失败，也继续执行本地状态清除（安全优先）
      }
    }

    setAuth(EMPTY_AUTH);
    writeStoredJson(STORAGE_KEYS.auth, null);
    setAuthModalOpen(false);
    setAccountPopoverOpen(false);
    setAuthNotice(createNotice("已成功退出登录。", "success"));
    if (typeof loadRemoteSettings === "function") await loadRemoteSettings(true, EMPTY_AUTH);
    if (typeof loadDocuments === "function") await loadDocuments(true);
  }

  function ensureAdmin(actionLabel) {
    if (isAdmin(auth)) return true;
    setAuthNotice(createNotice(`${actionLabel}需要管理员账户。`, "warning"));
    setAuthModalOpen(true);
    return false;
  }

  return {
    auth,
    setAuth,
    authModalOpen,
    setAuthModalOpen,
    accountPopoverOpen,
    setAccountPopoverOpen,
    authForm,
    setAuthForm,
    authBusy,
    authNotice,
    setAuthNotice,
    handleLoginSubmit,
    handleLogout,
    refreshCurrentUser,
    ensureAdmin,
    adminEnabled,
    accountName,
    accountInitial,
    accountExpiryText
  };
}
