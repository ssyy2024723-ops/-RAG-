/* ───────── API & Domain Types ───────── */

export interface AppSettings {
  apiBase: string;
  llmModel: string;
  llmApiBase: string;
  llmApiKey: string;
  embeddingModel: string;
  embeddingApiBase: string;
  embeddingApiKey: string;
  rerankModel: string;
  rerankApiBase: string;
  rerankApiKey: string;
  parser: string;
  retrievalDocumentCount: number;
  topKChunks: number;
  rerankTopN: number;
  useRerank: boolean;
  includeSources: boolean;
  retrievalMode: string;
  lightragQueryMode: string;
  chunkSize: number;
  chunkOverlap: number;
  chunkUnit: string;
  embeddingDimension: string;
  processingTimeoutSeconds: number;
  lightragLlmMaxAsync: number;
  lightragEmbeddingBatchNum: number;
  embeddingBatchSize: number;
  graphNodeLimit: number;
  graphFocusDepth: number;
}

export interface AuthUser {
  id: string;
  username: string;
  role: string;
}

export interface AuthState {
  accessToken: string;
  expiresAt: string;
  user: AuthUser | null;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  sources: SourceCitation[];
  appliedSettings?: Record<string, unknown> | null;
  pending?: boolean;
  error?: boolean;
  focusEntityId?: string;
  focusEntityLabel?: string;
  focusDocumentId?: string;
}

export interface SourceCitation {
  id?: string;
  document?: string;
  score?: number;
  page?: number | string;
  chunk?: number | string;
  snippet?: string;
}

export interface Session {
  id: string;
  title: string;
  createdAt: string;
  selectedDocumentIds: string[];
  messages: Message[];
}

export interface ProcessingJob {
  id: string;
  document_id: string;
  job_type: string;
  status: string;
  progress_percent: number;
  progress_message: string;
  error_message: string;
  started_at: string;
  finished_at: string;
  created_at: string;
}

export interface Document {
  id: string;
  name: string;
  original_filename: string;
  file_type: string;
  status: string;
  current_indexing_type: string;
  parser: string;
  created_at: string;
  updated_at: string;
  progress_percent: number;
  progress_message: string;
  latest_job: ProcessingJob | null;
  failure_reason: string;
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  document_id: string;
  description: string;
  aliases: string[];
  mention_count: number;
  chunk_count: number;
  chapter_coverage: number;
  score: number;
  is_primary: boolean;
  is_focus: boolean;
}

export interface GraphEdge {
  source: string;
  target: string;
  label: string;
  display_label: string;
  description: string;
  evidence: string;
  evidence_count: number;
  score: number;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  document_id: string;
  focus_entity_id: string;
  focus_entity_label: string;
  graph_depth: number;
  node_limit: number;
}

export interface GraphSearchResult {
  id: string;
  name: string;
  type: string;
  score: number;
  document_id: string;
  description?: string;
}

export interface Notice {
  message: string;
  tone: "success" | "warning" | "error" | "neutral";
}

export interface NavItem {
  id: string;
  href: string;
  label: string;
  kicker: string;
}

export interface StatusFilterOption {
  value: string;
  label: string;
}

export interface SelectOption {
  value: string;
  label: string;
}

export interface ChatPayload {
  question: string;
  session_id: string | null;
  parser: string;
  model: string;
  embedding_model: string;
  rerank_model: string;
  retrieval_document_count: number;
  top_k_chunks: number;
  rerank_top_n: number;
  use_rerank: boolean;
  include_sources: boolean;
  retrieval_mode: string;
  lightrag_query_mode: string;
  graph_node_limit: number;
  graph_focus_depth: number;
  selected_documents: string[];
}

export interface RemoteSettingsPayload {
  llm_model: string;
  llm_api_base: string;
  llm_api_key: string | null;
  embedding_model: string;
  embedding_api_base: string;
  embedding_api_key: string | null;
  rerank_model: string;
  rerank_api_base: string;
  rerank_api_key: string | null;
  parser: string;
  retrieval_document_count: number;
  top_k_chunks: number;
  rerank_top_n: number;
  use_rerank: boolean;
  include_sources: boolean;
  retrieval_mode: string;
  lightrag_query_mode: string;
  chunk_size: number;
  chunk_overlap: number;
  chunk_unit: string;
  embedding_dimension: string;
  processing_timeout_seconds: number;
  lightrag_llm_max_async: number;
  lightrag_embedding_batch_num: number;
  embedding_batch_size: number;
  graph_node_limit: number;
  graph_focus_depth: number;
}

/* ───────── Component Prop Types ───────── */

export interface DashboardAppProps {
  initialDrawer?: string | null;
  startGraphOpen?: boolean;
}

/* ───────── Palette Types ───────── */

export interface NodePalette {
  fill: string;
  stroke: string;
  label: string;
}
