
import type { ChunkCitation } from "./source";

export interface QueryRequest {
  session_id: string;
  prompt: string;
  top_k: number;
  filters: Record<string, unknown> | null;
}

export interface StatusEvent {
  type: "status";
  session_id: string;
  message: string;
}

export interface SourcesEvent {
  type: "sources";
  session_id: string;
  chunks: ChunkCitation[];
  retrieval_ms: number;
  translation_ms?: number;
  query_translation?: "translated" | "fallback" | "not_needed";
}

export interface TokenEvent {
  type: "token";
  session_id: string;
  content: string;
  text: string;
}

export interface DoneEvent {
  type: "done";
  session_id: string;
  message_id: string;
  persisted: boolean;
  persistence_ms: number;
  latency_ms: number;
  total_latency_ms: number;
  sources: ChunkCitation[];
  ttft_ms: number | null;
  retrieval_ms: number;
  translation_ms?: number;
  query_translation?: "translated" | "fallback" | "not_needed";
  llm_ttft_ms: number | null;
  generation_ms: number | null;
  model: string | null;
  prompt_eval_count: number | null;
  eval_count: number | null;
  done_reason: string | null;
  prompt_bytes?: number | null;
  ollama_timings_ms?: {
    load?: number | null;
    prompt_eval?: number | null;
    eval?: number | null;
    total?: number | null;
  } | null;
}

export interface ErrorEvent {
  type: "error";
  session_id: string;
  code: string;
  message: string;
}

export type ChatStreamEvent =
  | StatusEvent
  | SourcesEvent
  | TokenEvent
  | DoneEvent
  | ErrorEvent;

export type ChatStatus =
  | "idle"
  | "searching"
  | "generating"
  | "completed"
  | "stopped"
  | "error";

export interface ChatMessage {
  browserTtft?: number | null;
  historicalSourceIds?: string[];
  historicalMetrics?: {
    latency_ms: number;
    ttft_ms: number | null;
  };
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  sources?: ChunkCitation[];
  metrics?: DoneEvent;
  status?: ChatStatus;
}

export interface HistoryItem {
  id: string;
  session_id: string;
  prompt: string;
  response: string;
  cited_chunk_ids: string[];
  latency_ms: number;
  ttft_ms: number | null;
  created_at: string;
}

export interface HistoryResponse {
  items: HistoryItem[];
  total: number;
  limit: number;
  offset: number;
}



