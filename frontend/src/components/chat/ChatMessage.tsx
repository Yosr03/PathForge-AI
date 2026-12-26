
"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Copy, Check } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { getSource } from "@/services/api";

import type {
  ChatMessage as ChatMessageType,
} from "@/types/chat";

import type { ChunkCitation } from "@/types/source";

const titles = new Map<string, string>();

function HistoricalTitle({ id }: { id: string }) {
  const anchor = useRef<HTMLSpanElement>(null);
  const [title, setTitle] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;

    async function load() {
      try {
        let name = titles.get(id);
        if (!name) {
          const data = await getSource(id, signal);
          if (signal.aborted) return;
          name = data.metadata.title?.trim();
          if (name) {
            if (titles.size >= 200) titles.clear();
            titles.set(id, name);
          }
        }
        if (name && !signal.aborted) setTitle(name);
      } catch {
        // Keep the citation usable even if its title is unavailable.
      }
    }

    const node = anchor.current;
    let observer: IntersectionObserver | undefined;
    if (node && typeof IntersectionObserver !== "undefined") {
      observer = new IntersectionObserver(entries => {
        if (!signal.aborted && entries.some(entry => entry.isIntersecting)) {
          observer?.disconnect();
          void load();
        }
      });
      observer.observe(node);
    } else {
      void load();
    }
    return () => {
      observer?.disconnect();
      controller.abort();
    };
  }, [id]);

  return <span ref={anchor}>{title || "Source ESCO"}</span>;
}

interface ChatMessageProps {
  message: ChatMessageType;
  onSourceClick: (source: ChunkCitation) => void;
  onHistoricalSourceClick: (chunkId: string) => void;
}

export default function ChatMessage({
  message,
  onSourceClick,
  onHistoricalSourceClick,
}: ChatMessageProps) {
  const isAssistant = message.role === "assistant";

  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);

  async function copyResponse() {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setCopyError(false);
    } catch {
      setCopyError(true);
      setCopied(false);
    }
  }

  const isGenerating =
    message.status === "generating";

  return (
    <article
      className={`msg ${isAssistant ? "" : "me"}`}
    >
      {isAssistant && (
        <div className="message-heading">
          <b style={{ color: "var(--a)" }}>PathForge</b>
        </div>
      )}

      <div className="markdown-content">
        {isAssistant ? (
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {message.content}
          </ReactMarkdown>
        ) : (
          <p style={{ whiteSpace: "pre-wrap" }}>
            {message.content}
          </p>
        )}

        {message.status === "searching" &&
          !message.content && (
            <p>Recherche des documents ESCO...</p>
          )}

        {isGenerating && (
          <span className="stream-cursor" />
        )}
      </div>

      {isAssistant &&
        message.sources &&
        message.sources.length > 0 && (
          <div className="message-sources">
            <span className="tiny">
              Sources documentaires
            </span>

            <div>
              {message.sources.map((source, index) => (
                <button
                  type="button"
                  className="cite"
                  key={source.chunk_id}
                  onClick={() => onSourceClick(source)}
                >
                  [{index + 1}]{" "}
                  {source.metadata.title ?? "Source ESCO"}
                </button>
              ))}
            </div>
          </div>
        )}

      {isAssistant &&
        !!message.historicalSourceIds?.length && (
          <div className="message-sources">
            <span className="tiny">
              Sources documentaires
            </span>

            <div>
              {message.historicalSourceIds.map((id, index) => (
                <button
                  type="button"
                  className="cite"
                  key={id}
                  onClick={() => onHistoricalSourceClick(id)}
                >
                  [{index + 1}]{" "}<HistoricalTitle id={id} />
                </button>
              ))}
            </div>
          </div>
        )}

      

      {message.status === "stopped" && (
        <div className="notice">
          Génération interrompue par l&apos;utilisateur.
        </div>
      )}

      {message.status === "error" && (
        <div className="notice" role="alert">
          La réponse n&apos;a pas pu être terminée.
        </div>
      )}
      {isAssistant &&
        message.content &&
        message.status !== "generating" &&
        message.status !== "searching" && (
          <div className="response-actions">

            <button
              type="button"
              className="response-action"
              onClick={copyResponse}
              title={copied ? "Copié" : "Copier la réponse"}
              aria-label={copied ? "Réponse copiée" : "Copier la réponse"}
            >
              {copied ? <Check size={16} /> : <Copy size={16} />}
            </button>

            {copyError && (
              <span className="tiny" role="alert">
                Copie indisponible.
              </span>
            )}
          </div>
        )}

    </article>
  );
}

