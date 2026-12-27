"use client";

import { displayOccupation } from "@/lib/escoLocalization";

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
  const [copyStatus, setCopyStatus] = useState("");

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

  const rawRerank = source.metadata.rerank_score;

  const normalizedRerank =
    typeof rawRerank === "number" && Number.isFinite(rawRerank)
      ? 1 / (1 + Math.exp(-rawRerank))
      : undefined;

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
      label: "Cross-Encoder (score brut)",
      value: rawRerank,
    },
    {
      label: "Cross-Encoder (normalise 0-1)",
      value: normalizedRerank,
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

  async function copyReference() {
    try {
      await navigator.clipboard.writeText(`${uri}\nChunk: ${source.chunk_id}`);
      setCopyStatus("Reference copiee.");
    } catch {
      setCopyStatus("Copie indisponible.");
    }
  }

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
          {metadata.title ? displayOccupation(metadata.title) : "Source ESCO"}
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
              {metadata.type === "occupation" ? "Métier" : metadata.type === "skill" ? "Compétence" : "Autre type"}
            </span>
          )}
        </div>

        <div className="source-metadata">
          <span>Identifiant du fragment</span>
          <code>{source.chunk_id}</code>

          <span>Index du fragment</span>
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
            Consulter la référence
            <ExternalLink size={14} />
          </a>
        )}

        <button
          type="button"
          className="secondary source-link"
          onClick={copyReference}
        >
          Copier la reference
        </button>

        {copyStatus && (
          <p className="tiny" role="status">{copyStatus}</p>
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
          Le score Cross-Encoder normalise est obtenu par sigmoide du score brut.
          Il indique une pertinence documentaire relative, pas une probabilite
          calibree ni une probabilite de reussite professionnelle.
        </p>

        <hr />

        <div className="icon-button">
          <FileText size={17} />
          <strong>
            {document
              ? "Contenu intégral"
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
              Réessayer
            </button>
          </div>
        )}

        <p className="tiny">
              Texte original du document ESCO en anglais.
            </p>
            <div className="source-content">
          {document?.content ??
            source.content_snippet}
        </div>
      </div>
    </section>
  );
}
