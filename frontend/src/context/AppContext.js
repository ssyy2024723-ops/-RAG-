"use client";
import { createContext, useContext, useState } from "react";
import useAuth from "../hooks/useAuth";
import useSettings from "../hooks/useSettings";
import useDocuments from "../hooks/useDocuments";
import useDocumentTypes from "../hooks/useDocumentTypes";
import useSessions from "../hooks/useSessions";
import useChat from "../hooks/useChat";
import useGraph from "../hooks/useGraph";
import { DEFAULT_SETTINGS, normalizeText } from "../lib/dashboard";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const apiBase = normalizeText(DEFAULT_SETTINGS.apiBase).replace(/\/+$/, "");

  let settingsData, documentsData, documentTypesData;

  const authData = useAuth(
    apiBase,
    (...args) => settingsData?.loadRemoteSettings(...args),
    (...args) => documentsData?.loadDocuments(...args)
  );
  const { auth } = authData;

  settingsData = useSettings(auth);
  documentsData = useDocuments(auth, apiBase);
  documentTypesData = useDocumentTypes(auth, apiBase);
  const { readyDocuments, documents, processingSignature } = documentsData;

  const sessionsData = useSessions(readyDocuments, documents.length, processingSignature);
  const { activeSession, setSessions, replaceMessage } = sessionsData;

  const chatData = useChat(
    apiBase,
    auth,
    activeSession,
    settingsData.settings,
    setSessions,
    undefined,
    replaceMessage
  );

  const graphData = useGraph(
    apiBase,
    auth,
    settingsData.settings,
    activeSession,
    readyDocuments,
    undefined
  );

  const [selectedDocType, setSelectedDocType] = useState("");
  const [libraryTypeFilter, setLibraryTypeFilter] = useState("");

  const value = {
    ...settingsData,
    ...documentsData,
    ...documentTypesData,
    ...authData,
    ...sessionsData,
    ...chatData,
    ...graphData,
    selectedDocType,
    setSelectedDocType,
    libraryTypeFilter,
    setLibraryTypeFilter,
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
}

export function useAppContext() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error("useAppContext must be used within AppProvider");
  }
  return context;
}

export default AppProvider;
