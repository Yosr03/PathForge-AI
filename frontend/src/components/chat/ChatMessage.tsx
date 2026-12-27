
"use client";

import { displayOccupation, localizeAssistantText } from "@/lib/escoLocalization";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { remarkSourceCitations } from "@/lib/sourceCitations";
import { Copy, Check, Activity } from "lucide-react";
import { useState } from "react";
import AnalyticsDashboard from "@/components/analytics/AnalyticsDashboard";

import type {
  ChatMessage as ChatMessageType,
} from "@/types/chat";

import type { ChunkCitation } from "@/types/source";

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
  const displayedContent = isAssistant
    ? localizeAssistantText(message.content)
    : message.content;
  const citationCount = message.sources?.length || message.historicalSourceIds?.length || 0;

  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);

  async function copyResponse() {
    try {
      await navigator.clipboard.writeText(displayedContent);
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
          <ReactMarkdown
            remarkPlugins={[remarkGfm, [remarkSourceCitations, { count: citationCount }]]}
            components={{
              a({ href, children, title }) {
                const match = /^#pathforge-source-([1-9]\d*)$/.exec(href ?? "");

                if (match) {
                  const index = Number(match[1]) - 1;
                  const source = message.sources?.[index];
                  const historicalId = message.historicalSourceIds?.[index];

                  if (source || historicalId) {
                    return (
                      <button
                        type="button"
                        className="cite"
                        aria-label={`Consulter la source ${index + 1}`}
                        onClick={() => {
                          if (source) onSourceClick(source);
                          else if (historicalId) onHistoricalSourceClick(historicalId);
                        }}
                      >
                        {children}
                      </button>
                    );
                  }

                  return <span>{children}</span>;
                }

                return <a href={href} title={title}>{children}</a>;
              },
            }}
          >
            {displayedContent}
          </ReactMarkdown>
        ) : (
          <p style={{ whiteSpace: "pre-wrap" }}>
            {displayedContent}
          </p>
        )}

        {message.status === "searching" &&
          !displayedContent && (
            <p>Recherche des documents ESCO...</p>
          )}

        {isGenerating && (
          <span className="stream-cursor" />
        )}
      </div>

      {isAssistant &&
        message.sources &&
        message.sources.length > 0 && (
          <details
            className="message-sources compact-sources"
            hidden={message.status === "searching" || message.status === "generating"}
          >
            <summary>Sources ESCO</summary>
            <div>
              {message.sources.map((source, index) => (
                <button
                  type="button"
                  className="cite"
                  key={source.chunk_id}
                  onClick={() => onSourceClick(source)}
                >
                  [{index + 1}]{" "}
                  {source.metadata.title ? displayOccupation(source.metadata.title) : "Source ESCO"}
                </button>
              ))}
            </div>
          </details>
        )}

      {isAssistant &&
        !!message.historicalSourceIds?.length && (
          <details
            className="message-sources compact-sources"
            hidden={message.status === "searching" || message.status === "generating"}
          >
            <summary>Sources ESCO</summary>
            <div>
              {message.historicalSourceIds.map((id, index) => (
                <button
                  type="button"
                  className="cite"
                  key={id}
                  onClick={() => onHistoricalSourceClick(id)}
                >
                  [{index + 1}] Source ESCO
                </button>
              ))}
            </div>
          </details>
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
        displayedContent &&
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

            {message.metrics && (
              <AnalyticsDashboard
                metrics={message.metrics}
                browserTtft={message.browserTtft ?? null}
              />
            )}

            {message.historicalMetrics && (
              <details className="historical-metrics compact-analytics">
                <summary>
                  <Activity size={16} />
                  Performance
                </summary>

                <div className="historical-metrics-body">
                  <span className="cite">
                    Latence : {message.historicalMetrics.latency_ms} ms
                  </span>

                  <span className="cite">
                    TTFT : {message.historicalMetrics.ttft_ms === null
                      ? "N/D"
                      : `${message.historicalMetrics.ttft_ms} ms`}
                  </span>

                  <p className="tiny">
                    Autres métriques historiques non disponibles.
                  </p>
                </div>
              </details>
            )}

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



