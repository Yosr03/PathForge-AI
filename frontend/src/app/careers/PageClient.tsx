"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import careers from "@/data/careers.json";

const featured = [
  {
    title: "Data Scientist",
    icon: "∿",
    description: "Machine Learning · Statistiques",
    names: ["data scientist"],
  },
  {
    title: "Data Engineer",
    icon: "▤",
    description: "Big Data · Pipelines",
    names: ["data engineer"],
  },
  {
    title: "AI Engineer",
    icon: "✳",
    description: "Deep Learning · MLOps",
    names: ["artificial intelligence engineer", "AI engineer"],
  },
  {
    title: "BI Analyst",
    icon: "◫",
    description: "Reporting · Analyse",
    names: ["business intelligence analyst"],
  },
];

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener("pathforge-storage-updated", callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("pathforge-storage-updated", callback);
  };
}

function getServerSnapshot() {
  return "";
}

export default function CareersPage() {
  const router = useRouter();
  const storage = useScopedStorage();
  const [query, setQuery] = useState("");
  const [notice, setNotice] = useState("");

  const selected = useSyncExternalStore(
    subscribe, () => storage.getItem("pathforge.target-career") ?? "", getServerSnapshot
  );
  const target = careers.find(c => c.uri === selected || c.title.toLowerCase() === selected.toLowerCase());

  function selectCareer(uri: string) {
    storage.setItem("pathforge.target-career", uri);
    storage.removeItem("pathforge.skill-gap");
    router.push("/skills");
  }

  const filtered = query.trim()
    ? careers.filter(c =>
        c.title.toLowerCase().includes(
          query.trim().toLowerCase()
        )
      ).slice(0, 30)
    : [];

  return (
    <>
      <div className="eyebrow">EXPLORATION DES MÉTIERS</div>

      <h2>Métiers à découvrir</h2>
      <p>Explorez quatre métiers de la data et de l’intelligence artificielle ou recherchez un autre métier dans le catalogue ESCO.</p>
      {target && <p>Métier ciblé · <strong>{target.title}</strong></p>}

      <div className="grid">
        {featured.map(card => {
          const career = careers.find(c =>
            card.names.some(name =>
              name.toLowerCase() === c.title.toLowerCase()
            )
          );

          return (
            <button
              key={card.title}
              className="tile"
              aria-current={career && target?.uri === career.uri ? "true" : undefined}
              style={career && target?.uri === career.uri ? {outline: "2px solid var(--a)"} : undefined}
              onClick={() => {
                if (career) {
                  selectCareer(career.uri);
                } else {
                  setNotice(
                    `Aucune correspondance ESCO exacte pour ${card.title}. Choisissez un métier dans le catalogue.`
                  );
                  setQuery(card.names[0]);
                }
              }}
            >
              <div style={{
                height: 90,
                borderRadius: 15,
                background: "linear-gradient(135deg,var(--b),var(--c))",
                display: "grid",
                placeItems: "center",
                fontSize: 48,
                color: "var(--a)"
              }}>
                {card.icon}
              </div>

              <h3>{card.title}</h3>
              <p>{card.description}</p>
              {career ? (target?.uri === career.uri ? "Métier ciblé · Revoir mon analyse" : "Analyser mes compétences") : "Rechercher dans le catalogue"}
            </button>
          );
        })}
      </div>

      <div className="panel">
        <h3>Explorer le catalogue ESCO</h3>

        <input
          aria-label="Rechercher un métier"
          placeholder="Rechercher un métier…"
          value={query}
          onChange={event => {
            setQuery(event.target.value);
            setNotice("");
          }}
        />

        {notice && <p role="status">{notice}</p>}

        {filtered.map(career => (
          <button
            className="career-search-result"
            key={career.uri}
            onClick={() => selectCareer(career.uri)}
          >
            <span>{career.title}</span>
            <span>→</span>
          </button>
        ))}

        {query.trim() && !filtered.length && (
          <p>Aucun métier trouvé.</p>
        )}
      </div>
    </>
  );
}