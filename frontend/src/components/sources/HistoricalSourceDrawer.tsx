"use client";

import { displayOccupation } from "@/lib/escoLocalization";

import { useEffect, useState } from "react";
import { BookOpen, X, ExternalLink } from "lucide-react";
import { getSource } from "@/services/api";
import type { SourceChunkResponse } from "@/types/source";

interface Props {
  chunkId: string;
  onClose: () => void;
}

export default function HistoricalSourceDrawer({
  chunkId,
  onClose,
}: Props) {
  const [source, setSource] =
    useState<SourceChunkResponse | null>(null);

  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();

    getSource(chunkId, controller.signal)
      .then(data => {
        if (!controller.signal.aborted) {
          setSource(data);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError(true);
        }
      });

    return () => controller.abort();
  }, [chunkId]);

  return (
    <section className="source-detail">
      <div className="source-detail-header">
        <span className="icon-button">
          <BookOpen size={17} />
          Source historique
        </span>

        <button
          className="source-close"
          onClick={onClose}
          aria-label="Fermer la source"
        >
          <X size={17} />
        </button>
      </div>

      <div className="source-detail-body">
        {error ? (
          <p role="alert">Source indisponible.</p>
        ) : !source ? (
          <p role="status">Chargement de la source...</p>
        ) : (
          <>
            <h3>{source.metadata.title ? displayOccupation(source.metadata.title) : "Source ESCO"}</h3>

            <div className="source-tags">
              <span className="pill">
                {source.metadata.source}
              </span>

              {source.metadata.source_version && (
                <span className="pill">
                  {source.metadata.source_version}
                </span>
              )}
            </div>

            <div className="source-metadata">
              <span>Identifiant du fragment</span>
              <code>{source.chunk_id}</code>

              <span>Index</span>
              <strong>{source.metadata.chunk_index}</strong>

              <span>URI documentaire</span>
              <code>{source.document_id}</code>
            </div>

            <p className="tiny">
              Scores de recherche historiques non disponibles.
            </p>

            <p className="tiny">
              Texte original du document ESCO en anglais.
            </p>
            <div className="source-content">
              {source.content}
            </div>

            {/^https?:\/\//i.test(source.document_id) && (
              <a
                className="source-link"
                href={source.document_id}
                target="_blank"
                rel="noopener noreferrer"
              >
                Consulter ESCO
                <ExternalLink size={14} />
              </a>
            )}
          </>
        )}
      </div>
    </section>
  );
}
