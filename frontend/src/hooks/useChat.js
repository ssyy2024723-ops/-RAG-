"use client";

import { useState } from "react";
import { post } from "../lib/apiClient";
import {
  buildChatPayload,
  createId,
  createNotice,
  normalizeText
} from "../lib/dashboard";

export default function useChat(
  apiBase,
  auth,
  activeSession,
  settings,
  setSessions,
  setWorkspaceNotice,
  replaceMessage
) {
  const [question, setQuestion] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [workspaceNotice, setWorkspaceNoticeInner] = useState(
    createNotice("先选择可用文档，再开始问答或图谱探索。")
  );

  const syncNotice = (notice) => {
    setWorkspaceNoticeInner(notice);
    if (setWorkspaceNotice) setWorkspaceNotice(notice);
  };

  async function handleSubmitChat() {
    const prompt = normalizeText(question);
    if (!prompt || chatBusy || !activeSession) return;

    const sessionId = activeSession.id;
    const pendingId = createId("message");
    const nextTitle =
      activeSession.messages.length === 0 && /^会话 \d+$/.test(activeSession.title)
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
                  content: "正在整理答案...",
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
    syncNotice(createNotice("正在将问题提交到后端..."));

    try {
      const payload = buildChatPayload({
        question: prompt,
        settings,
        session: activeSession
      });
      const data = await post(apiBase, '/chat', payload, { auth });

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

      syncNotice(createNotice("已成功收到回答。", "success"));
    } catch (error) {
      replaceMessage(sessionId, pendingId, {
        id: pendingId,
        role: "assistant",
        content: `回答请求失败：${error.message}`,
        createdAt: new Date().toISOString(),
        sources: [],
        error: true
      });
      syncNotice(createNotice(`问答请求失败：${error.message}`, "error"));
    } finally {
      setChatBusy(false);
    }
  }

  return {
    question,
    setQuestion,
    chatBusy,
    workspaceNotice,
    setWorkspaceNotice: setWorkspaceNoticeInner,
    handleSubmitChat
  };
}
