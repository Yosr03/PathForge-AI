"use client";

import { careerMatches, displayOccupation } from "@/lib/escoLocalization";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useState } from "react";
import { useRouter } from "next/navigation";
import careers from "@/data/careers.json";

const featured = [
  {
    title: "Scientifique des données",
    icon: "∿",
    description: "Apprentissage automatique · Statistiques",
    names: ["data scientist"],
  },
  {
    title: "Ingénieur de données",
    icon: "▤",
    description: "Données massives · Chaînes de traitement",
    names: ["data engineer"],
  },
  {
    title: "Ingénieur en intelligence artificielle",
    icon: "✳",
    description: "Apprentissage profond · MLOps",
    names: ["artificial intelligence engineer", "AI engineer"],
  },
  {
    title: "Analyste décisionnel",
    icon: "◫",
    description: "Rapports · Analyse",
    names: ["business intelligence analyst"],
  },
];

export default function CareersPage() {
  const router = useRouter();
  const storage = useScopedStorage();
  const [query, setQuery] = useState("");
  const [notice, setNotice] = useState("");

  function selectCareer(uri: string) {
    storage.setItem("pathforge.target-career", uri);
    storage.removeItem("pathforge.skill-gap");
    router.push("/skills");
  }

  const filtered = query.trim()
    ? careers.filter(c =>
        careerMatches(c.title, query)
      ).slice(0, 30)
    : [];

  return (
    <>
      <div className="eyebrow">EXPLORATION DES MÉTIERS</div>

      <h2>Explorez les métiers</h2>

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
              onClick={() => {
                if (career) {
                  selectCareer(career.uri);
                } else {
                  setNotice(
                    `Aucune correspondance ESCO exacte pour ${card.title}. Choisissez un métier dans le catalogue.`
                  );
                  setQuery(
                    card.names.includes("artificial intelligence engineer")
                      ? "artificial intelligence"
                      : "business intelligence"
                  );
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
              Découvrir
            </button>
          );
        })}
      </div>

      <div className="panel">
        <h3>Explorer d&apos;autres métiers</h3>

        <input
          aria-label="Rechercher un métier"
          placeholder="Rechercher dans le catalogue ESCO..."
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
            <span>{displayOccupation(career.title)}</span>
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
