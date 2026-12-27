"use client";

import {
  Activity,
  Clock,
  Database,
  Zap,
  Cpu,
  FileText,
  Gauge,
} from "lucide-react";

import type { DoneEvent } from "@/types/chat";

interface AnalyticsDashboardProps {
  metrics: DoneEvent | null;
  browserTtft: number | null;
}

function formatTime(value: number | null | undefined) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return "N/D";
  }

  return value >= 1000
    ? `${(value / 1000).toFixed(2)} s`
    : `${Math.round(value)} ms`;
}

export default function AnalyticsDashboard({
  metrics,
  browserTtft,
}: AnalyticsDashboardProps) {
  if (!metrics) {
    return null;
  }

  const timings = metrics.ollama_timings_ms;
  const evalMs = timings?.eval;

  const throughput =
    typeof metrics.eval_count === "number" &&
    typeof evalMs === "number" &&
    Number.isFinite(evalMs) && evalMs > 0
      ? metrics.eval_count / (evalMs / 1000)
      : null;

  const cosineScores = metrics.sources
    .map(source => source.metadata.cosine_score)
    .filter((score): score is number =>
      typeof score === "number" && Number.isFinite(score)
    );

  const meanCosine = cosineScores.length
    ? cosineScores.reduce((sum, score) => sum + score, 0) / cosineScores.length
    : null;

  const indicators = [
    {
      label: "Similarite cosinus moyenne",
      value: meanCosine === null ? "N/D" : meanCosine.toFixed(4),
      icon: Gauge,
      description: `Sur ${cosineScores.length} sources avec score disponible`,
    },
    {
      label: "Premier jeton côté serveur",
      value: formatTime(metrics.ttft_ms),
      icon: Zap,
      description: "Temps avant le premier jeton",
    },
    {
      label: "Recherche documentaire",
      value: formatTime(metrics.retrieval_ms),
      icon: Database,
      description: "Recherche documentaire",
    },
    {
      label: "Génération",
      value: formatTime(metrics.generation_ms),
      icon: Cpu,
      description: "Appel LLM complet (chargement, prompt, decodage)",
    },
    {
      label: "Latence totale",
      value: formatTime(metrics.total_latency_ms),
      icon: Clock,
      description: "Traitement backend complet",
    },
    {
      label: "Jetons générés",
      value: metrics.eval_count ?? "N/D",
      icon: FileText,
      description: "Jetons de sortie du modèle",
    },
    {
      label: "Débit moyen",
      value: throughput === null
        ? "N/D"
        : `${throughput.toFixed(1)} t/s`,
      icon: Gauge,
      description: "Tokens par seconde (temps de decodage Ollama)",
    },
  ];

  const phases = [
    ...(typeof metrics.translation_ms === "number" &&
      metrics.translation_ms > 0
      ? [{
          label: metrics.query_translation === "fallback"
            ? "Préparation linguistique (repli)"
            : "Traduction de la requête",
          value: metrics.translation_ms,
          color: "#9475d6",
        }]
      : []),
    {
      label: "Recherche documentaire",
      value: metrics.retrieval_ms,
      color: "#416cc7",
    },
    ...(timings && [timings.load, timings.prompt_eval, timings.eval].every(
      (value) => typeof value === "number" && Number.isFinite(value) && value >= 0,
    ) ? [
      { label: "Chargement du modele", value: timings.load, color: "#b68add" },
      { label: "Traitement du prompt", value: timings.prompt_eval, color: "#e1a13d" },
      { label: "Generation des tokens", value: timings.eval, color: "#34a880" },
    ] : [
      { label: "Generation LLM totale", value: metrics.generation_ms, color: "#68a9df" }
    ]),
    {
      label: "Persistance",
      value: metrics.persistence_ms,
      color: "#84b8aa",
    },
  ].filter(
    (phase) =>
      typeof phase.value === "number" &&
      Number.isFinite(phase.value) &&
      phase.value >= 0
  );

  const maxPhase = Math.max(
    1,
    ...phases.map((phase) => Number(phase.value))
  );

  return (
    <details className="analytics-dashboard compact-analytics">
      <summary className="analytics-summary">
        <div className="icon-button">
          <Activity size={16} />
          <span>Performance</span>
        </div>

        
      </summary>

      <div className="analytics-body">
        <p className="tiny">
          Métriques mesurées pour cette réponse.
        </p>

        <div className="analytics-grid">
          {indicators.map((indicator) => {
            const Icon = indicator.icon;

            return (
              <div
                className="analytics-card"
                key={indicator.label}
              >
                <div className="analytics-label">
                  <Icon size={16} />
                  {indicator.label}
                </div>

                <div className="analytics-value">
                  {indicator.value}
                </div>

                <span className="tiny">
                  {indicator.description}
                </span>
              </div>
            );
          })}
        </div>

        <div className="analytics-chart">
          <h3>Duree des phases de traitement</h3>

          {phases.map((phase) => (
            <div
              className="analytics-phase"
              key={phase.label}
            >
              <div className="analytics-phase-label">
                <span>{phase.label}</span>
                <strong>
                  {formatTime(phase.value)}
                </strong>
              </div>

              <div className="analytics-track">
                <div
                  className="analytics-bar"
                  style={{
                    width: `${Number(phase.value) / maxPhase * 100}%`,
                    backgroundColor: phase.color,
                  }}
                />
              </div>
            </div>
          ))}

          <p className="tiny">
            Comparaison des durees mesurees.
            Les phases ne constituent pas
            necessairement toute la latence.
          </p>
        </div>

        <div className="analytics-meta">
          <div>
            <span>Modele LLM</span>
            <strong>{metrics.model ?? "N/D"}</strong>
          </div>

          <div>
            <span>Sources recuperees</span>
            <strong>{metrics.sources.length}</strong>
          </div>

          <div>
            <span>Tokens du prompt</span>
            <strong>
              {metrics.prompt_eval_count ?? "N/D"}
            </strong>
          </div>

          <div>
            <span>Premier jeton côté navigateur</span>
            <strong>{formatTime(browserTtft)}</strong>
          </div>

          <div>
            <span>Persistance PostgreSQL</span>
            <strong>
              {metrics.persisted
                ? "Confirmée"
                : "Non enregistree"}
            </strong>
          </div>

          <div>
            <span>Fin de génération</span>
            <strong>
              {metrics.done_reason === "stop" ? "Terminée normalement" : metrics.done_reason === "length" ? "Limite de longueur atteinte" : metrics.done_reason ? "Autre motif" : "Non disponible"}
            </strong>
          </div>
        </div>
      </div>
    </details>
  );
}

