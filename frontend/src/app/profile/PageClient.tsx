"use client";

import { useState } from "react";
import { useStudentProfile } from "@/hooks/useStudentProfile";
import type { StudentProfile } from "@/types/profile";

const fields: [keyof StudentProfile, string, number][] = [
  ["lastName", "Nom", 1],
  ["firstName", "Prénom", 1],
  ["field", "Formation", 1],
  ["skills", "Compétences", 2],
  ["projects", "Projets et stages", 2],
  ["goals", "Ambitions", 2],
];

export default function ProfilePage() {
  const { profile, saveProfile } = useStudentProfile();
  const [draft, setDraft] = useState<Partial<StudentProfile>>({});
  const [saved, setSaved] = useState(false);

  const values = { ...profile, ...draft };

  return (
    <>
      <div className="eyebrow">PROFIL ÉTUDIANT</div>
      <h2>Votre profil professionnel</h2>

      <form
        className="panel student-profile-form"
        onSubmit={(event) => {
          event.preventDefault();
          saveProfile(values);
          setSaved(true);
        }}
      >
        {fields.map(([key, label, rows]) => (
          <div key={key}>
            <label htmlFor={`p_${key}`}>{label}</label>

            <textarea
              id={`p_${key}`}
              rows={rows}
              value={values[key]}
              required={key === "firstName" || key === "lastName" || key === "field"}
              onChange={(event) => {
                setDraft(previous => ({
                  ...previous,
                  [key]: event.target.value,
                }));
                setSaved(false);
              }}
            />
          </div>
        ))}

        <p>
          <button className="cta" type="submit">
            Enregistrer mon profil
          </button>{" "}
          <span role="status">
            {saved ? "✓ Profil enregistré" : ""}
          </span>
        </p>
      </form>
    </>
  );
}
