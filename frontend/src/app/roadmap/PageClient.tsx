"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import type { SkillGapResponse } from "@/types/skillGap";
import { useStudentProfile } from "@/hooks/useStudentProfile";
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

  const { profile } = useStudentProfile();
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
  let profileSkillsKey = "";

  try {
    const parsed = saved.gap ? JSON.parse(saved.gap) : null;

    if (parsed && parsed.occupation_uri === career?.uri) {
      result = parsed;
      profileSkillsKey = parsed.profileSkillsKey ?? "";
    }
  } catch {
    result = null;
  }

  const skills = Array.from(new Set(profile.skills.split(/[,;\n]+/).map(s => s.trim()).filter(Boolean)));
  if (!career || !result || profileSkillsKey !== JSON.stringify(skills)) {
    return (
      <>
        <h2>Votre parcours professionnel</h2>
        <div className="panel">
          <p>{career ? "Actualisez votre analyse pour construire un parcours adapté à votre profil." : "Choisissez un métier pour commencer."}</p>
          <button className="cta" onClick={() => router.push(career ? "/skills" : "/careers")}>
            {career ? "Actualiser mon analyse" : "Choisir un métier"}
          </button>
        </div>
      </>
    );
  }

  const essential = result.essential.not_declared;
  const optional = result.optional.not_declared;
  const title = career.title.charAt(0).toUpperCase() + career.title.slice(1);

  function list(items: string[]) {
    const badges = (values: string[]) => values.map((item,i) =>
      <span className="pill" key={i} style={{whiteSpace:"normal"}}>{item}</span>);
    return (
      <>
        {badges(items.slice(0,5))}
        {items.length > 5 && <details style={{marginTop:10}}>
          <summary style={{cursor:"pointer",color:"var(--a)"}}>Voir les {items.length-5} autres</summary>
          {badges(items.slice(5))}
        </details>}
      </>
    );
  }

  return (
    <>
      <h2>Votre parcours professionnel</h2>
      <p>Métier ciblé · <strong>{title}</strong>{" · "}
        <button style={{color:"var(--a)",fontWeight:700}} onClick={() => router.push("/skills")}>Revoir mon analyse</button>
      </p>
      <div className="panel">
        <div className="timeline">
          <span className="pill">01 · L’essentiel</span>
          <h3>Faire le point sur les compétences du métier</h3>
          <p>{essential.length ? "Repérez celles que vous maîtrisez déjà, puis choisissez une compétence à travailler." : "Aucune compétence essentielle supplémentaire à vérifier."}</p>
          {list(essential)}
        </div>
        <div className="timeline">
          <span className="pill">02 · Spécialisation</span>
          <h3>Explorer les compétences complémentaires</h3>
          <p>{optional.length ? "Sélectionnez une piste en fonction de vos intérêts et de votre projet." : "Aucune compétence complémentaire supplémentaire à explorer."}</p>
          {list(optional)}
        </div>
        <div className="timeline">
          <span className="pill">03 · Pratique</span>
          <h3>Réaliser un projet</h3>
          <p>Choisissez une mission représentative du métier de {title}. Définissez le résultat attendu et une façon de le mesurer.</p>
        </div>
        <div className="timeline">
          <span className="pill">04 · Portfolio</span>
          <h3>Présenter votre travail</h3>
          <p>Rassemblez une démonstration, une explication de vos choix et un résultat mesurable pour votre prochain entretien.</p>
        </div>
      </div>
      <button type="button" className="cta" onClick={() => router.push("/assistant")}>
        Affiner avec l’assistant
      </button>
    </>
  );
}
