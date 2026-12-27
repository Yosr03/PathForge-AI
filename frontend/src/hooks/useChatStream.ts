
"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";
import { useAuth } from "@/components/auth/AuthProvider";

import {
  useState,
  useRef,
  useEffect,
  useCallback,
} from "react";

import { ApiError, streamChat } from "@/services/api";
import { loadConversation } from "@/lib/conversationHistory";
import { rememberSession } from "@/lib/chatSessions";

import type {
  ChatMessage,
  ChatStatus,
  DoneEvent,
} from "@/types/chat";

import type { ChunkCitation } from "@/types/source";

export function useChatStream() {
  const storage = useScopedStorage();
  const { status: authStatus } = useAuth();
  const sessionRef = useRef<string | null>(null);
  const [activeSessionId, setActiveSessionId] =
    useState<string | null>(null);
  const [isRestoring, setIsRestoring] = useState(false);

  const controllerRef =
    useRef<AbortController | null>(null);

  const [messages, setMessages] =
    useState<ChatMessage[]>([]);

  const [status, setStatus] =
    useState<ChatStatus>("idle");

  const [statusMessage, setStatusMessage] =
    useState("");

  const [sources, setSources] =
    useState<ChunkCitation[]>([]);

  const [metrics, setMetrics] =
    useState<DoneEvent | null>(null);

  const [error, setError] =
    useState<string | null>(null);

  const [browserTtft, setBrowserTtft] =
    useState<number | null>(null);

  const isStreaming =
    status === "searching" ||
    status === "generating";

  useEffect(() => {
    return () => {
      const controller = controllerRef.current;
      controllerRef.current = null;
      controller?.abort();
    };
  }, []);

  const sendMessage = useCallback(
    async (
      question: string,
      contextualizedPrompt?: string
    ) => {
      if (controllerRef.current) return;

      const text = question.trim();

      const prompt = (
        contextualizedPrompt ?? text
      ).trim();

      if (
        text.length < 3 ||
        prompt.length < 3 ||
        prompt.length > 2000
      ) {
        setError(
          "La requête doit contenir entre 3 et 2 000 caractères."
        );
        return;
      }

      const sessionId =
        sessionRef.current ?? crypto.randomUUID();

      sessionRef.current = sessionId;
      setActiveSessionId(sessionId);

      const controller = new AbortController();
      controllerRef.current = controller;

      const userId = crypto.randomUUID();
      const assistantId = crypto.randomUUID();
      const createdAt = new Date().toISOString();

      const startTime = performance.now();

      let firstToken = true;
      let responseBrowserTtft: number | null = null;
      let buffer = "";

      setError(null);
      setSources([]);
      setMetrics(null);
      setBrowserTtft(null);
      setStatus("searching");
      setStatusMessage(
        "Recherche des documents ESCO..."
      );

      setMessages((previous) => [
        ...previous,
        {
          id: userId,
          role: "user",
          content: text,
          createdAt,
        },
        {
          id: assistantId,
          role: "assistant",
          content: "",
          createdAt,
          status: "searching",
          sources: [],
        },
      ]);

      function updateAssistant(
        changes: Partial<ChatMessage>
      ) {
        setMessages((previous) =>
          previous.map((message) =>
            message.id === assistantId
              ? { ...message, ...changes }
              : message
          )
        );
      }

      try {
        await streamChat(
          {
            session_id: sessionId,
            prompt,
            top_k: 5,
            filters: null,
          },
          controller.signal,

          (event) => {
            if (
              controller.signal.aborted ||
              controllerRef.current !== controller
            ) {
              return;
            }

            switch (event.type) {
              case "status": {
                const generating =
                  event.message
                    .toLowerCase()
                    .includes("generating");

                const nextStatus = generating
                  ? "generating"
                  : "searching";

                setStatus(nextStatus);

                setStatusMessage(
                  generating
                    ? "Génération de la réponse..."
                    : "Recherche des documents ESCO..."
                );

                updateAssistant({
                  status: nextStatus,
                });

                break;
              }

              case "sources":
                setSources(event.chunks);

                updateAssistant({
                  sources: event.chunks,
                });

                break;

              case "token":
                if (firstToken) {
                  responseBrowserTtft = performance.now() - startTime;
                  setBrowserTtft(responseBrowserTtft);

                  firstToken = false;
                }

                buffer += event.content;

                setStatus("generating");

                updateAssistant({
                  content: buffer.replace(/\S+$/u, ""),
                  status: "generating",
                });

                break;

              case "done":
                if (event.persisted) {
                  if (authStatus === "authenticated") rememberSession(storage, sessionId);
                }
                setMetrics(event);
                setSources(event.sources);
                setStatus("completed");
                setStatusMessage("");

                updateAssistant({
                  content: buffer,
                  sources: event.sources,
                  metrics: event,
                  browserTtft: responseBrowserTtft,
                  status: "completed",
                });

                break;

              case "error":
                throw new Error("Impossible de terminer la demande.");
            }
          }
        );
      } catch (cause) {
        if (
          controller.signal.aborted ||
          controllerRef.current !== controller
        ) {
          return;
        }

        const message =
          cause instanceof ApiError
            ? cause.message
            : "Une erreur inattendue est survenue.";

        setError(message);
        setStatus("error");
        setStatusMessage("Erreur de communication.");

        updateAssistant({
          content: buffer,
          status: "error",
        });
      } finally {
        if (controllerRef.current === controller) {
          controllerRef.current = null;
        }
      }
    },
    [authStatus, storage]
  );

  const stop = useCallback(() => {
    const controller = controllerRef.current;

    if (!controller) return;

    controllerRef.current = null;
    controller.abort();

    setStatus("stopped");
    setStatusMessage("Génération interrompue.");

    setMessages((previous) =>
      previous.map((message, index) =>
        index === previous.length - 1 &&
        message.role === "assistant" &&
        (
          message.status === "searching" ||
          message.status === "generating"
        )
          ? { ...message, status: "stopped" }
          : message
      )
    );
  }, []);

  const newChat = useCallback(() => {
    const controller = controllerRef.current;

    controllerRef.current = null;
    controller?.abort();

    sessionRef.current = crypto.randomUUID();
    setActiveSessionId(sessionRef.current);
    setIsRestoring(false);

    setMessages([]);
    setSources([]);
    setMetrics(null);
    setError(null);
    setBrowserTtft(null);
    setStatus("idle");
    setStatusMessage("");
  }, []);

  const restoreConversation = useCallback(
    async (sessionId: string) => {
      controllerRef.current?.abort();

      const controller = new AbortController();
      controllerRef.current = controller;

      setIsRestoring(true);
      setError(null);
      setStatus("idle");
      setStatusMessage("Chargement de la conversation...");

      try {
        const items = await loadConversation(
          sessionId,
          controller.signal
        );

        if (
          controller.signal.aborted ||
          controllerRef.current !== controller
        ) return;

        const restored: ChatMessage[] = items.flatMap(
          (item) => [
            {
              id: `${item.id}-user`,
              role: "user",
              content: item.prompt
                .split("\n\nProfil")[0]
                .replace(/^Question\s*:\s*/i, ""),
              createdAt: item.created_at,
            },
            {
              id: `${item.id}-assistant`,
              role: "assistant",
              content: item.response,
              createdAt: item.created_at,
              status: "completed",
              historicalSourceIds: item.cited_chunk_ids,
              historicalMetrics: {
                latency_ms: item.latency_ms,
                ttft_ms: item.ttft_ms,
              },
            },
          ]
        );

        sessionRef.current = sessionId;
        setActiveSessionId(sessionId);
        setMessages(restored);
        setSources([]);
        setMetrics(null);
        setBrowserTtft(null);
        setStatus("completed");
        setStatusMessage("");

      } catch {
        if (!controller.signal.aborted) {
          setError("Impossible de restaurer la conversation.");
          setStatus("error");
          setStatusMessage("");
        }
      } finally {
        if (controllerRef.current === controller) {
          controllerRef.current = null;
          setIsRestoring(false);
        }
      }
    },
    []
  );

  return {
    activeSessionId,
    isRestoring,
    restoreConversation,
    messages,
    status,
    statusMessage,
    sources,
    metrics,
    error,
    browserTtft,
    isStreaming,
    sendMessage,
    stop,
    newChat,
  };
}




