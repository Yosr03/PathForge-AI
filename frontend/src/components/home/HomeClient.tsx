"use client";

import { useStudentProfile } from "@/hooks/useStudentProfile";

import { useRouter } from "next/navigation";

export default function Home() {
  const router = useRouter();
  const { profile } = useStudentProfile();
  const greetingName = profile.firstName.trim();

  const steps = [
    {
      x: 40, y: 280,
      color: "--coral",
      label: "Vous",
      tx: 72, ty: 262,
    },
    {
      x: 180, y: 180,
      color: "--mint",
      label: "Explorer",
      tx: 214, ty: 186,
    },
    {
      x: 355, y: 50,
      color: "--sun",
      label: "Réussir",
      tx: 326, ty: 100,
    },
  ];

  const journey = [
    ["01", "Se connaître", "Construire votre profil", "/profile"],
    ["02", "Explorer", "Découvrir les métiers", "/careers"],
    ["03", "Évoluer", "Tracer votre parcours", "/roadmap"],
  ];

  return (
    <>
      <div className="hero">
        <div className="heroText">
          <div className="eyebrow">
            ORIENTATION INTELLIGENTE
          </div>

          <h1>
            Construisez votre<br />
            <span style={{ color: "var(--a)" }}>
              avenir professionnel.
            </span>
          </h1>

          <p>
            Explorez les métiers, valorisez vos compétences
            et identifiez les prochaines étapes de votre parcours.
          </p>

          <button
            className="cta"
            onClick={() => router.push("/assistant")}
          >
            Commencer l&apos;exploration
          </button>
        </div>

        <svg
          className="orb"
          viewBox="0 0 400 320"
          role="img"
          aria-label="Chemin en trois étapes"
        >
          <path
            d="M40 280C180 290 250 240 180 180S180 70 355 50"
            fill="none"
            stroke="#fff"
            strokeWidth="30"
            strokeLinecap="round"
          />

          <path
            d="M40 280C180 290 250 240 180 180S180 70 355 50"
            fill="none"
            stroke="var(--a)"
            strokeWidth="4"
            strokeDasharray="2 14"
            strokeLinecap="round"
          />

          {steps.map(step => (
            <g key={step.label}>
              <circle
                cx={step.x}
                cy={step.y}
                r="24"
                fill={`var(${step.color})`}
              />
              <text
                x={step.tx}
                y={step.ty}
                fontSize="18"
                fontWeight="700"
                fill="var(--ink)"
              >
                {step.label}
              </text>
            </g>
          ))}
        </svg>
      </div>

      <p className="eyebrow" style={{ marginTop: 30 }}>
        VOTRE ESPACE PERSONNEL
      </p>

      <h2>Bonjour{greetingName ? " " + greetingName : ""} !</h2>

      <div className="journey">
        {journey.map(([number, title, description, path]) => (
          <button
            className="tile"
            key={number}
            onClick={() => router.push(path)}
          >
            <div className="num">{number}</div>
            <h3>{title}</h3>
            <p>{description}</p>
          </button>
        ))}
      </div>
    </>
  );
}

