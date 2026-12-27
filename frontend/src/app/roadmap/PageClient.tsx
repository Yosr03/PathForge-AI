"use client";

import { displayOccupation, displaySkill } from "@/lib/escoLocalization";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import type { SkillGapResponse } from "@/types/skillGap";
import careers from "@/data/careers.json";

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener("pathforge-storage-updated", callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("pathforge-storage-updated", callback);
  };
}

function getServerSnapshot() {
  return '{"career":null,"gap":null}';
}

export default function RoadmapPage() {
  const router = useRouter();
  const storage = useScopedStorage();

  const snapshot = useSyncExternalStore(
    subscribe,
    () => JSON.stringify({
      career: storage.getItem("pathforge.target-career"),
      gap: storage.getItem("pathforge.skill-gap"),
    }),
    getServerSnapshot
  );

  const saved = JSON.parse(snapshot);

  const career = careers.find(
    c =>
      c.uri === saved.career ||
      c.title.toLowerCase() === saved.career?.toLowerCase()
  );

  let result: SkillGapResponse | null = null;

  try {
    const parsed = saved.gap ? JSON.parse(saved.gap) : null;

    if (parsed && parsed.occupation_uri === career?.uri) {
      result = parsed;
    }
  } catch {
    result = null;
  }

  const essential = result?.essential.not_declared ?? [];
  const optional = result?.optional.not_declared ?? [];

  const chapters = [
    {
      number: "01",
      title: "Compétences essentielles",
      description: "Exigences ESCO à examiner en priorité",
      skills: essential.slice(0, 4),
    },
    {
      number: "02",
      title: "Compétences optionnelles",
      description: "Compétences complémentaires du métier",
      skills: optional,
    },
    {
      number: "03",
      title: "Créer",
      description: career
        ? `Réaliser un projet en lien avec le métier ${displayOccupation(career.title)}.`
        : "Projet et mise en pratique",
      skills: [],
    },
    {
      number: "04",
      title: "Se lancer",
      description: "Portfolio et préparation professionnelle",
      skills: [],
    },
  ];

  return (
    <>
      <div className="eyebrow">PLAN DE DÉVELOPPEMENT</div>

      <h2>Votre parcours professionnel</h2>

      <p>Métier cible : {career ? displayOccupation(career.title) : "À définir"}</p>

      {result && (
        <p className="tiny">
          Parcours indicatif construit à partir des exigences ESCO
          et des compétences déclarées. Il ne constitue pas
          une certification de votre niveau.
        </p>
      )}

      {!result && (
        <p>
          <button
            style={{ color: "var(--a)", fontWeight: 700 }}
            onClick={() => router.push("/skills")}
          >
            Analyser mes compétences pour personnaliser mon parcours
          </button>
        </p>
      )}

      <div className="panel">
        {result && chapters.map(chapter => (
          <div className="timeline" key={chapter.number}>
            <span className="pill">
              CHAPITRE {chapter.number}
            </span>

            <h3>{chapter.title}</h3>

            <p>{chapter.description}</p>

            {chapter.skills.length > 0 && (
              <div style={{
                display: "flex",
                flexWrap: "wrap",
                gap: 6,
                marginTop: 10
              }}>
                {chapter.skills.map((skill, index) => (
                  <span
                    className="pill"
                    key={`${displaySkill(skill)}-${index}`}
                  >
                    {displaySkill(skill)}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <button
        className="cta"
        onClick={() => router.push("/assistant")}
      >
        Affiner avec l&apos;assistant
      </button>

      
    </>
  );
}

