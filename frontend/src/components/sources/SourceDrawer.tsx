"use client";

import { useEffect, useState } from "react";
import {
  BookOpen,
  X,
  ExternalLink,
  FileText,
  LoaderCircle,
} from "lucide-react";

import { getSource } from "@/services/api";

import type {
  ChunkCitation,
  SourceChunkResponse,
} from "@/types/source";

interface SourceDrawerProps {
  source: ChunkCitation;
  onClose: () => void;
}

interface SourceResult {
  chunkId: string;
  data: SourceChunkResponse | null;
  error: string | null;
}

export default function SourceDrawer({
  source,
  onClose,
}: SourceDrawerProps) {
  const [result, setResult] =
    useState<SourceResult | null>(null);

  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    getSource(source.chunk_id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setResult({
            chunkId: source.chunk_id,
            data,
            error: null,
          });
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setResult({
            chunkId: source.chunk_id,
            data: null,
            error: "Impossible de charger le document complet.",
          });
        }
      });

    return () => controller.abort();
  }, [source.chunk_id, attempt]);

  const current =
    result?.chunkId === source.chunk_id
      ? result
      : null;

  const document = current?.data ?? null;
  const error = current?.error ?? null;
  const loading = current === null;

  const metadata =
    document?.metadata ?? source.metadata;

  const scores = [
    {
      label: "Score de citation (RRF)",
      value: source.score,
    },
    {
      label: "Similarite cosinus",
      value: source.metadata.cosine_score,
    },
    {
      label: "Fusion RRF",
      value: source.metadata.rrf_score,
    },
    {
      label: "Reranking",
      value: source.metadata.rerank_score,
    },
  ].filter(
    (item) =>
      typeof item.value === "number" &&
      Number.isFinite(item.value)
  );

  const uri =
    document?.document_id ?? source.document_id;

  const safeUri =
    /^https?:\/\//i.test(uri) ? uri : null;

  return (
    <section
      className="source-detail"
      aria-label="Detail de la source ESCO"
    >
      <div className="source-detail-header">
        <div className="icon-button">
          <BookOpen size={18} />
          <strong>Document ESCO</strong>
        </div>

        <button
          type="button"
          className="source-close"
          aria-label="Fermer le document"
          onClick={onClose}
        >
          <X size={18} />
        </button>
      </div>

      <div className="source-detail-body">
        <div className="eyebrow">
          REFERENTIEL OFFICIEL
        </div>

        <h3>
          {metadata.title ?? "Source ESCO"}
        </h3>

        <div className="source-tags">
          <span className="pill">ESCO</span>

          {metadata.source_version && (
            <span className="pill">
              v{metadata.source_version}
            </span>
          )}

          {metadata.type && (
            <span className="pill">
              {metadata.type}
            </span>
          )}
        </div>

        <div className="source-metadata">
          <span>Identifiant du chunk</span>
          <code>{source.chunk_id}</code>

          <span>Index du chunk</span>
          <strong>
            {metadata.chunk_index ?? "Non disponible"}
          </strong>

          <span>URI du document</span>
          <code>{uri}</code>
        </div>

        {safeUri && (
          <a
            href={safeUri}
            target="_blank"
            rel="noopener noreferrer"
            className="secondary source-link"
          >
            Consulter la reference
            <ExternalLink size={14} />
          </a>
        )}

        <hr />

        <h3 className="source-section-title">
          Scores de recherche
        </h3>

        <div className="source-scores">
          {scores.map((score) => (
            <div
              className="source-score"
              key={score.label}
            >
              <span>{score.label}</span>

              <strong>
                {Number(score.value).toFixed(4)}
              </strong>
            </div>
          ))}
        </div>

        <p className="tiny">
          Ces scores mesurent la pertinence
          documentaire, pas la probabilite
          de reussite professionnelle.
        </p>

        <hr />

        <div className="icon-button">
          <FileText size={17} />
          <strong>
            {document
              ? "Contenu integral"
              : "Extrait documentaire"}
          </strong>
        </div>

        {loading && (
          <div className="source-loading" role="status">
            <LoaderCircle size={16} />
            Chargement du document...
          </div>
        )}

        {error && (
          <div className="chat-error" role="alert">
            {error}

            <button
              type="button"
              className="secondary"
              onClick={() => {
                setResult(null);
                setAttempt((value) => value + 1);
              }}
            >
              Reessayer
            </button>
          </div>
        )}

        <div className="source-content">
          {document?.content ??
            source.content_snippet}
        </div>
      </div>
    </section>
  );
}
