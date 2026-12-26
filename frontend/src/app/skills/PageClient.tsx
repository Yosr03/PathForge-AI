"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useEffect, useState, useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import { useStudentProfile } from "@/hooks/useStudentProfile";
import { getSkillGap } from "@/services/api";
import type { SkillGapResponse } from "@/types/skillGap";
import careers from "@/data/careers.json";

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

function SkillMap({ declared, missing }: { declared: string[]; missing: string[] }) {
  const nodes = [declared[0], declared[1], missing[0], missing[1]];
  if (!nodes.some(Boolean)) return null;
  return (
    <section className="panel">
      <h3>Carte des compétences</h3>
      <style>{`
        .pf-skill-map {
          display:grid; grid-template-columns:36% 28% 36%; grid-template-rows:1fr 1fr;
          position:relative; isolation:isolate; place-items:center; width:100%;
          max-width:680px; margin:16px auto; min-height:250px;
        }
        .pf-skill-map .pf-node {
          display:grid; place-items:center; text-align:center; box-sizing:border-box;
          width:fit-content; min-width:min(92px,100%); min-height:92px; max-width:100%;
          margin:12px 0; padding:16px 20px; border-radius:46px; font-size:15px;
          color:#261d50; line-height:1.4; white-space:normal; overflow-wrap:anywhere;
          text-wrap:balance; position:relative; z-index:1;
        }
        .pf-skill-map .pf-center {
          grid-column:2; grid-row:1/3; background:var(--a); color:white;
          width:min(112px,90%); aspect-ratio:1; border-radius:50%; display:grid;
          place-items:center; text-align:center; font-weight:600; z-index:1;
          font-size:15px; line-height:1.2; overflow-wrap:anywhere;
        }
        .pf-skill-map .pf-lines {position:absolute; inset:0; width:100%; height:100%; pointer-events:none}
        @media (max-width:540px) {
          .pf-skill-map .pf-node {font-size:13px; padding:14px 7px; min-height:72px; min-width:min(72px,100%); border-radius:24px}
          .pf-skill-map .pf-center {font-size:12px}
        }
      `}</style>
      <div className="pf-skill-map">
        <svg className="pf-lines" aria-hidden="true">
          {nodes.map((label,i) => label && (
            <line key={i} x1="50%" y1="50%" x2={i%2 ? "82%" : "18%"} y2={i<2 ? "25%" : "75%"} stroke="var(--a)" strokeWidth="1.6" />
          ))}
        </svg>
        <div className="pf-center">Mon profil</div>
        {nodes.map((label,i) => label && (
          <div className="pf-node" key={i} style={{
            gridColumn: i%2 ? 3 : 1, gridRow: i<2 ? 1 : 2,
            background: i<2 ? "#ebe7ff" : "#ffece7"
          }}>
            <span style={{minWidth:0, maxWidth:"100%"}}>{label}</span>
          </div>
        ))}
      </div>
      <p style={{textAlign:"center",fontSize:13}}>Aperçu · Violet : compétences déclarées · Corail : compétences à vérifier</p>
    </section>
  );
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
          JSON.stringify({ ...data, profileSkillsKey: skillsKey })
        );
      })
      .catch(() => {
        if (controller.signal.aborted) return;

        setOutcome({
          key: requestKey,
          result: null,
          error: "Analyse indisponible. Réessayez dans un instant.",
        });
      });

    return () => controller.abort();
  }, [careerUri, skillsKey, requestKey, storage]);

  const career = careers.find(c => c.uri === careerUri);

  const missing = result?.essential.not_declared ?? [];

  const group = result?.essential;
  const score = group?.coverage_percent;
  const title = career?.title;
  return (
    <>
      <h2>Analyse de vos compétences</h2>
      <p>
        {title && <>Métier ciblé · <strong>{title.charAt(0).toUpperCase() + title.slice(1)}</strong>{" · "}</>}
        <button style={{ color: "var(--a)", fontWeight: 700 }} onClick={() => router.push("/careers")}>
          {career ? "Changer de métier" : "Choisir un métier"}
        </button>
      </p>
      {loading && <p role="status">Analyse en cours…</p>}
      {error && <p role="alert">{error}</p>}
          <style>{`
            .pf-coverage {margin: 14px 0 20px; max-width: 100%; color:#534f69; font-size:14px}
            .pf-coverage > summary {display:block; list-style:none; cursor:pointer; border-radius:6px; padding:5px 0}
            .pf-coverage > summary::-webkit-details-marker {display:none}
            .pf-coverage > summary:focus-visible {outline:2px solid var(--a);outline-offset:4px}
            .pf-coverage .pf-info {display:inline-grid;place-items:center;border:1px solid #aaa3c8;border-radius:50%;width:16px;height:16px;font:italic 12px Georgia;color:#60558b}
            .pf-coverage[open] .pf-info,.pf-coverage summary:hover .pf-info {background:#eeeaff}
            .pf-coverage > p {font-size:13px;line-height:1.55;margin:6px 0;color:#605c72}
          `}</style>
      {group && (
        <details className="pf-coverage">
          <summary title="Comment est calculée la couverture ?">
            <span style={{display:"flex",alignItems:"center",justifyContent:"space-between",flexWrap:"wrap",gap:6}}>
              <span>Compétences essentielles reconnues · {group.matched.length} sur {group.total}{" "}
                <span className="pf-info" aria-hidden="true">i</span>
              </span>
              <span style={{fontWeight:600,color:"var(--a)",whiteSpace:"nowrap"}}>
                {typeof score === "number" && Number.isFinite(score)
                  ? score.toLocaleString("fr-FR",{minimumFractionDigits:1,maximumFractionDigits:1}) + " %"
                  : "Pourcentage indisponible"}
              </span>
            </span>
            {typeof score === "number" && Number.isFinite(score) && (
              <span aria-hidden="true" style={{display:"block",marginTop:8,height:4,background:"#edeaf7",borderRadius:8}}>
                <span style={{display:"block",height:"100%",width:Math.max(0,Math.min(100,score))+"%",background:"var(--a)",borderRadius:8}} />
              </span>
            )}
          </summary>
          <p>Ce pourcentage indique la part des compétences essentielles retrouvées dans votre profil. Les synonymes peuvent passer inaperçus. Ce calcul ne mesure pas votre niveau de maîtrise.</p>
        </details>
      )}

      <div className="grid">
        <div className="panel">
          <h3>Compétences essentielles reconnues</h3>
          {!career && <p>Choisissez un métier pour lancer la comparaison.</p>}
          {group && !group.matched.length && <p>Aucune correspondance trouvée pour ces intitulés.</p>}
          {group?.matched.map((m, i) => (
            <span className="pill" style={{background:"#def5ed", color:"#195746",whiteSpace:"normal"}} key={i}>
              {m.esco_skill}{m.declared_skill.toLowerCase() !== m.esco_skill.toLowerCase() && " · " + m.declared_skill}
            </span>
          ))}
          <h3 style={{marginTop: 20}}>Mes compétences déclarées</h3>
          {skills.map(skill => <span key={skill} className="pill" style={{whiteSpace:"normal"}}>{skill}</span>)}
          {!skills.length && <p>Aucune compétence déclarée.</p>}
          <p><button style={{color:"var(--a)",fontWeight:700}} onClick={() => router.push("/profile")}>Modifier mon profil</button></p>
        </div>
        <div className="panel">
          <h3>Compétences essentielles à vérifier</h3>
          {group && <p>Ces intitulés ne figurent pas parmi les correspondances. Vous en maîtrisez peut-être déjà certains.</p>}
          {group && !missing.length && <p>Aucune compétence supplémentaire à vérifier.</p>}
          {missing.slice(0,6).map(skill => <span className="pill" key={skill} style={{whiteSpace:"normal"}}>{skill}</span>)}
          {missing.length > 6 && <details style={{marginTop:12}}>
            <summary style={{cursor:"pointer",color:"var(--a)"}}>Voir les {missing.length-6} autres</summary>
            {missing.slice(6).map(skill => <span className="pill" key={skill} style={{whiteSpace:"normal"}}>{skill}</span>)}
          </details>}
        </div>
      </div>
      {result && <SkillMap declared={skills} missing={missing} />}
      {result && <button className="cta" onClick={() => router.push("/roadmap")}>Construire mon parcours</button>}
    </>
  );
}
