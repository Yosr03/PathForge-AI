"use client";

import { displayOccupation, displaySkill } from "@/lib/escoLocalization";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useEffect, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import { useStudentProfile } from "@/hooks/useStudentProfile";
import { getSkillGap } from "@/services/api";
import type { SkillGapResponse } from "@/types/skillGap";
import careers from "@/data/careers.json";

const positions = [
  { x: 60, y: 40 },
  { x: 240, y: 40 },
  { x: 55, y: 150 },
  { x: 245, y: 150 },
];

function subscribeCareer(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener("pathforge-storage-updated", callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("pathforge-storage-updated", callback);
  };
}

function getServerCareerSnapshot() {
  return "";
}

export default function SkillsPage() {
  const router = useRouter();
  const storage = useScopedStorage();
  const { profile } = useStudentProfile();

  const savedCareer = useSyncExternalStore(
    subscribeCareer,
    () => storage.getItem("pathforge.target-career") ?? "",
    getServerCareerSnapshot
  );

  const careerUri = careers.find(
    c =>
      c.uri === savedCareer ||
      c.title.toLowerCase() === savedCareer.toLowerCase()
  )?.uri ?? "";

  const [outcome, setOutcome] = useState<{
    key: string;
    result: SkillGapResponse | null;
    error: string;
  } | null>(null);

  const skills = Array.from(
    new Set(
      profile.skills
        .split(/[,;\n]+/)
        .map(s => s.trim())
        .filter(Boolean)
    )
  );

  const skillsKey = JSON.stringify(skills);



  const requestKey = JSON.stringify([careerUri, skillsKey]);

  const current = outcome?.key === requestKey
    ? outcome
    : null;

  const result = current?.result ?? null;
  const error = current?.error ?? "";
  const loading = Boolean(careerUri) && current === null;

  useEffect(() => {
    if (!careerUri) return;

    const controller = new AbortController();
    const declaredSkills: string[] = JSON.parse(skillsKey);

    storage.removeItem("pathforge.skill-gap");

    getSkillGap(
      {
        occupation_uri: careerUri,
        skills: declaredSkills,
      },
      controller.signal
    )
      .then(data => {
        if (controller.signal.aborted) return;

        setOutcome({
          key: requestKey,
          result: data,
          error: "",
        });

        storage.setItem(
          "pathforge.skill-gap",
          JSON.stringify(data)
        );
      })
      .catch(() => {
        if (controller.signal.aborted) return;

        setOutcome({
          key: requestKey,
          result: null,
          error: "Analyse indisponible. Vérifiez le backend.",
        });
      });

    return () => controller.abort();
  }, [careerUri, skillsKey, requestKey, storage]);

  const career = careers.find(c => c.uri === careerUri);

  const missing = result?.essential.not_declared ?? [];

  const nodes = [
    ...skills.slice(0, 2).map(label => ({
      label,
      missing: false,
    })),
    ...missing.slice(0, 2).map(label => ({
      label: displaySkill(label),
      missing: true,
    })),
  ].slice(0, 4);

  return (
    <>
      <div className="eyebrow">ANALYSE DES COMPÉTENCES</div>

      <h2>Analyse de votre profil</h2>

      <p>
        Objectif : {career ? displayOccupation(career.title) : "À définir"}
        {" · "}
        <button
          style={{ color: "var(--a)", fontWeight: 700 }}
          onClick={() => router.push("/careers")}
        >
          Choisir un métier
        </button>
      </p>

      <div className="grid">
        <div className="panel">
          <h3>Compétences déclarées</h3>

          {skills.map(skill => (
            <span className="pill" key={skill}>
              {skill}
            </span>
          ))}

          {!skills.length && (
            <p>Aucune compétence déclarée.</p>
          )}
        </div>

        <div className="panel">
          <h3>Compétences essentielles à examiner</h3>

          {loading && <p>Analyse en cours...</p>}

          {error && <p role="alert">{error}</p>}

          {!result && !loading && !error && (
            <p>
              Choisissez un métier pour comparer vos compétences au référentiel ESCO.
            </p>
          )}

          {result && (
            <>
              <p className="tiny">
                Comparaison textuelle avec les libellés ESCO en anglais.
                Une compétence non rapprochée ne signifie pas
                nécessairement qu&apos;elle n&apos;est pas maîtrisée.
              </p>

              {result.unmatched_declared_skills.length > 0 && (
                <p className="tiny">
                  Libellés déclarés non reconnus :{" "}
                  {result.unmatched_declared_skills.join(", ")}.
                </p>
              )}
              <div style={{
                maxHeight: 180,
                overflowY: "auto"
              }}>
                {missing.map(skill => (
                  <span className="pill" key={displaySkill(skill)}>
                    {displaySkill(skill)}
                  </span>
                ))}
              </div>

              {!missing.length && (
                <p>
                  Aucune compétence essentielle non déclarée.
                </p>
              )}

              <p style={{ fontSize: 12 }}>
                Correspondance textuelle essentielle :{" "}
                {result.essential.coverage_percent === null
                  ? "N/D"
                  : `${result.essential.coverage_percent.toFixed(1)} %`}
              </p>
            </>
          )}
        </div>
      </div>

      <div className="panel">
        <h3>Aperçu des compétences</h3>

        <svg
          viewBox="0 0 300 190"
          width="100%"
          style={{ maxHeight: 300 }}
          role="img"
          aria-label="Carte des compétences"
        >
          {nodes.map((node, index) => (
            <path
              key={`line-${index}`}
              d={`M150 95L${positions[index].x} ${positions[index].y}`}
              stroke="var(--a)"
              fill="none"
            />
          ))}

          <circle
            cx="150"
            cy="95"
            r="34"
            fill="var(--a)"
          />

          <text
            x="150"
            y="98"
            textAnchor="middle"
            fill="white"
            fontSize="11"
          >
            Mon profil
          </text>

          {nodes.map((node, index) => {
            const { x, y } = positions[index];

            return (
              <g key={`${node.label}-${index}`}>
                <title>{node.label}</title>

                <circle
                  cx={x}
                  cy={y}
                  r="27"
                  fill={node.missing ? "#ffece7" : "var(--b)"}
                />

                <text
                  x={x}
                  y={y + 3}
                  textAnchor="middle"
                  fontSize="9"
                  fill="var(--ink)"
                >
                  {node.label.length > 12
                    ? node.label.slice(0, 11) + "…"
                    : node.label}
                </text>
              </g>
            );
          })}
        </svg>

        {result && (
          <p style={{
            fontSize: 12,
            textAlign: "center"
          }}>
            Violet : compétences déclarées ·
            Corail : libellés essentiels non rapprochés
          </p>
        )}
      </div>

      <button
        className="cta"
        disabled={!result || loading}
        style={{
          opacity: !result || loading ? 0.5 : 1
        }}
        onClick={() => router.push("/roadmap")}
      >
        Construire mon parcours
      </button>

      
    </>
  );
}
