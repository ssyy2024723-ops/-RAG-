"use client";

import { startTransition, useEffect, useState } from "react";
import {
  createSession,
  getDocumentStatus,
  normalizeSessionBundle,
  readStoredJson,
  writeStoredJson,
  STORAGE_KEYS
} from "../lib/dashboard";

export default function useSessions(readyDocuments, documentsLength, processingSignature) {
  const [booted, setBooted] = useState(false);
  const initialSession = createSession(1);
  const [sessions, setSessions] = useState([initialSession]);
  const [activeSessionId, setActiveSessionId] = useState(initialSession.id);

  const activeSession = sessions.find((session) => session.id === activeSessionId) ?? null;
  const selectedDocumentIds = activeSession?.selectedDocumentIds ?? [];

  useEffect(() => {
    const storedBundle = normalizeSessionBundle(
      readStoredJson(STORAGE_KEYS.sessions, { sessions: [] })
    );
    const nextSessions = storedBundle.sessions.length
      ? storedBundle.sessions
      : [createSession(1)];
    const nextActiveSessionId =
      storedBundle.activeSessionId &&
      nextSessions.some((session) => session.id === storedBundle.activeSessionId)
        ? storedBundle.activeSessionId
        : nextSessions[0].id;

    setSessions(nextSessions);
    setActiveSessionId(nextActiveSessionId);
    setBooted(true);
  }, []);

  useEffect(() => {
    if (!booted) return;
    writeStoredJson(STORAGE_KEYS.sessions, { activeSessionId, sessions });
  }, [booted, activeSessionId, sessions]);

  useEffect(() => {
    if (!booted) return;

    if (sessions.length && !sessions.some((session) => session.id === activeSessionId)) {
      setActiveSessionId(sessions[0].id);
    }
  }, [booted, sessions, activeSessionId]);

  useEffect(() => {
    if (!documentsLength) return;
    const readyIds = new Set(readyDocuments.map((document) => document.id));
    setSessions((current) =>
      current.map((session) => ({
        ...session,
        selectedDocumentIds: session.selectedDocumentIds.filter((id) => readyIds.has(id))
      }))
    );
  }, [documentsLength, processingSignature]);

  function handleCreateSession() {
    const next = createSession(sessions.length + 1);
    startTransition(() => {
      setSessions((current) => [next, ...current]);
      setActiveSessionId(next.id);
    });
  }

  function handleSelectSession(sessionId) {
    setActiveSessionId(sessionId);
  }

  function handleToggleSessionDocument(documentId) {
    const isReady = readyDocuments.some((document) => document.id === documentId);
    if (!isReady) return;

    setSessions((current) =>
      current.map((session) =>
        session.id === activeSessionId
          ? {
              ...session,
              selectedDocumentIds: session.selectedDocumentIds.includes(documentId)
                ? session.selectedDocumentIds.filter((id) => id !== documentId)
                : [...session.selectedDocumentIds, documentId]
            }
          : session
      )
    );
  }

  function handleSelectVisibleReadyDocuments(filteredDocuments) {
    const readyIds = filteredDocuments
      .filter((document) => getDocumentStatus(document) === "ready")
      .map((document) => document.id);

    if (!readyIds.length) return;

    updateActiveSession((session) => ({
      ...session,
      selectedDocumentIds: Array.from(new Set([...session.selectedDocumentIds, ...readyIds]))
    }));
  }

  function handleClearSelectedDocuments() {
    updateActiveSession((session) => ({
      ...session,
      selectedDocumentIds: []
    }));
  }

  function updateActiveSession(updater) {
    setSessions((current) =>
      current.map((session) => (session.id === activeSession?.id ? updater(session) : session))
    );
  }

  function replaceMessage(sessionId, messageId, nextMessage) {
    setSessions((current) =>
      current.map((session) =>
        session.id === sessionId
          ? {
              ...session,
              messages: session.messages.map((message) =>
                message.id === messageId ? nextMessage : message
              )
            }
          : session
      )
    );
  }

  function handleClearMessages() {
    updateActiveSession((session) => ({
      ...session,
      messages: []
    }));
  }

  function handleDeleteSession(sessionId) {
    setSessions((current) => {
      const next = current.filter((session) => session.id !== sessionId);
      if (activeSessionId === sessionId) {
        setActiveSessionId(next[0]?.id ?? null);
      }
      return next;
    });
  }

  return {
    sessions,
    setSessions,
    activeSessionId,
    activeSession,
    selectedDocumentIds,
    handleCreateSession,
    handleSelectSession,
    handleToggleSessionDocument,
    handleSelectVisibleReadyDocuments,
    handleClearSelectedDocuments,
    updateActiveSession,
    replaceMessage,
    handleClearMessages,
    handleDeleteSession
  };
}
