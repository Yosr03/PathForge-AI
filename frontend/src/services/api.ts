
import { fetchEventSource } from "@microsoft/fetch-event-source";

import type {
  QueryRequest,
  ChatStreamEvent,
} from "@/types/chat";

import type {
  SourceChunkResponse,
} from "@/types/source";

export const API_URL = (
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    credentials: "include",
    cache: "no-store",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    throw new ApiError(
      `Erreur API : HTTP ${response.status}`,
      response.status
    );
  }

  return response.json() as Promise<T>;
}

export interface HealthResponse {
  status: "healthy" | "degraded";
  version: string;
  services: Record<string, boolean>;
  timestamp: string;
}

export function getHealth() {
  return request<HealthResponse>("/health");
}

export function getSource(
  chunkId: string,
  signal?: AbortSignal
) {
  return request<SourceChunkResponse>(
    `/api/v1/sources/${encodeURIComponent(chunkId)}`,
    { signal }
  );
}

export async function streamChat(
  payload: QueryRequest,
  signal: AbortSignal,
  onEvent: (event: ChatStreamEvent) => void
): Promise<void> {
  let completed = false;

  await fetchEventSource(
    `${API_URL}/api/v1/chat/stream`,
    {
      method: "POST",

      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
      },

      body: JSON.stringify(payload),

      signal,

      credentials: "include",

      openWhenHidden: true,

      async onopen(response) {
        if (!response.ok) {
          throw new ApiError(
            `Connexion impossible : HTTP ${response.status}`,
            response.status
          );
        }

        const contentType =
          response.headers.get("content-type") ?? "";

        if (!contentType.includes("text/event-stream")) {
          throw new ApiError(
            "Le serveur ne retourne pas un flux SSE."
          );
        }
      },

      onmessage(message) {
        if (signal.aborted || completed || !message.data) {
          return;
        }

        const event = JSON.parse(
          message.data
        ) as ChatStreamEvent;

        if (event.session_id !== payload.session_id) {
          throw new ApiError(
            "Identifiant de session incohérent."
          );
        }

        if (event.type === "error") {
          throw new ApiError(
            event.code === "NO_RELEVANT_DOCUMENTS"
              ? "Aucun document ESCO pertinent trouvé."
              : "Impossible de terminer la demande. Veuillez réessayer."
          );
        }

        if (event.type === "done") {
          completed = true;
        }

        onEvent(event);
      },

      onclose() {
        if (!completed && !signal.aborted) {
          throw new ApiError(
            "Le flux SSE a été interrompu avant la fin."
          );
        }
      },

      onerror(error) {
        // Aucun retry automatique sur une requête POST.
        throw error;
      },
    }
  );
}

export function getHistory(
  sessionId: string,
  limit = 10,
  offset = 0,
  signal?: AbortSignal
) {
  if (!sessionId.trim()) {
    throw new ApiError("Identifiant de session obligatoire.");
  }

  const params = new URLSearchParams({
    session_id: sessionId,
    limit: String(limit),
    offset: String(offset),
  });

  return request<import("@/types/chat").HistoryResponse>(
    `/api/v1/history?${params.toString()}`,
    { signal }
  );
}


export async function getSkillGap(
  payload: import("@/types/skillGap").SkillGapRequest,
  signal?: AbortSignal
): Promise<import("@/types/skillGap").SkillGapResponse> {
  const response = await fetch(
    `${API_URL}/api/v1/profile/skill-gap`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(payload),
      signal,
      credentials: "include",
      cache: "no-store",
    }
  );

  if (!response.ok) {
    throw new Error(`Erreur Skill Gap : ${response.status}`);
  }

  return response.json();
}



// Authentication

export function registerUser(
  payload: import("@/types/auth").RegisterRequest
) {
  return request<import("@/types/auth").AuthResponse>(
    "/api/v1/auth/register",
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export function loginUser(
  payload: import("@/types/auth").LoginRequest
) {
  return request<import("@/types/auth").AuthResponse>(
    "/api/v1/auth/login",
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export function getCurrentUser(signal?: AbortSignal) {
  return request<import("@/types/auth").AuthUser>(
    "/api/v1/auth/me",
    { signal }
  );
}

export function logoutUser() {
  return request<import("@/types/auth").LogoutResponse>(
    "/api/v1/auth/logout",
    { method: "POST" }
  );
}
