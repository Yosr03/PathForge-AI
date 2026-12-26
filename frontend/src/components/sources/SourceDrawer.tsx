"use client";

import { useEffect, useState } from "react";
import { BookOpen, X } from "lucide-react";
import { getSource } from "@/services/api";
import type { ChunkCitation, SourceChunkResponse } from "@/types/source";

type Props = { chunkId: string; onClose: () => void; citation?: ChunkCitation };

function splitContent(text: string) {
  const parts = text.trim().split(/(?:^|\s+)(Description|Essential skills|Optional skills)\s*:\s*/i);
  const sections: Record<string, string> = {};
  for (let i = 1; i < parts.length; i += 2) {
    const label = parts[i].toLowerCase();
    sections[label] = [sections[label], parts[i + 1].trim()].filter(Boolean).join(", ");
  }
  const intro = parts[0].trim();
  const description = [sections.description && /^Occupation\s*:/i.test(intro) ? "" : intro, sections.description].filter(Boolean).join("\n");
  const skills = (key: string) => Array.from(new Set((sections[key] || "").split(/[,;\n]/).map(s => s.trim()).filter(Boolean)));
  return { description, essential: skills("essential skills"), optional: skills("optional skills") };
}

function Skills({ title, items, optional = false }: { title: string; items: string[]; optional?: boolean }) {
  if (!items.length) return null;
  const badges = (values: string[]) => (
    <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginTop: 10 }}>
      {values.map(item => (
        <span key={item} className="pill" style={{
          whiteSpace: "normal", overflowWrap: "anywhere", maxWidth: "100%",
          background: optional ? "#e3f7f0" : "#f0edff", color: optional ? "#165c4f" : "#493397",
        }}>{item}</span>
      ))}
    </div>
  );
  return (
    <section style={{ marginTop: 24 }}>
      <h4 style={{ margin: 0 }}>{title}</h4>
      {badges(items.slice(0, 6))}
      {items.length > 6 && (
        <details style={{ marginTop: 12 }}>
          <summary style={{ cursor: "pointer", color: "#5843ba" }}>Autres compétences ({items.length - 6})</summary>
          {badges(items.slice(6))}
        </details>
      )}
    </section>
  );
}

function Sheet({ chunkId, onClose, citation }: Props) {
  const [source, setSource] = useState<SourceChunkResponse | null>(null);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getSource(chunkId, controller.signal)
      .then(data => { if (!controller.signal.aborted) setSource(data); })
      .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => controller.abort();
  }, [chunkId, attempt]);

  const title = source?.metadata.title || citation?.metadata.title || "";
  const text = source?.content?.trim() || citation?.content_snippet?.trim() || "";
  const { description, essential, optional } = splitContent(text);
  return (
    <section className="source-detail" aria-label="Fiche métier ESCO">
      <div className="source-detail-header">
        <div className="icon-button"><BookOpen size={18} /><strong>Fiche métier · ESCO</strong></div>
        <button type="button" className="source-close" aria-label="Fermer la fiche" onClick={onClose}><X size={18} /></button>
      </div>
      <div className="source-detail-body">
        {title && <h3>{title.charAt(0).toUpperCase() + title.slice(1)}</h3>}
        {!source && !failed && <p role="status">Chargement de la fiche…</p>}
        {failed && (
          <div role="alert">
            <p>La fiche complète est indisponible.</p>
            <button className="secondary" type="button" onClick={() => {
              setFailed(false);
              setAttempt(value => value + 1);
            }}>Réessayer</button>
          </div>
        )}
        {source && !text && <p>Aucune description disponible.</p>}
        {text && (
          <>
            {description && (
              <>
                <h4>{source?.content?.trim() ? "À propos du métier" : "Extrait"}</h4>
                <p style={{ lineHeight: 1.65, whiteSpace: "pre-line", overflowWrap: "anywhere" }}>{description}</p>
              </>
            )}
            <Skills title="Compétences essentielles" items={essential} />
            <Skills title="Compétences complémentaires" items={optional} optional />
          </>
        )}
      </div>
    </section>
  );
}

export function CareerSheet(props: Props) {
  return <Sheet key={props.chunkId} {...props} />;
}

export default function SourceDrawer({ source, onClose }: { source: ChunkCitation; onClose: () => void }) {
  return <CareerSheet chunkId={source.chunk_id} citation={source} onClose={onClose} />;
}
