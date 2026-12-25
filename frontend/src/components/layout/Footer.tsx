"use client";

import { useRouter } from "next/navigation";

export default function Footer() {
  const router = useRouter();

  return (
    <footer>
      <div className="fg">
        <div>
          <div className="fb">PathForge AI</div>
          <p>
            Votre compagnon d’orientation, de la découverte
            des métiers à votre premier projet.
          </p>
        </div>

        <div className="fc">
          <h4>Explorer</h4>
          <button onClick={() => router.push("/")}>
            Découvrir
          </button>
          <button onClick={() => router.push("/careers")}>
            Métiers
          </button>
          <button onClick={() => router.push("/assistant")}>
            Assistant IA
          </button>
        </div>

        <div className="fc">
          <h4>Mon espace</h4>
          <button onClick={() => router.push("/profile")}>
            Profil
          </button>
          <button onClick={() => router.push("/skills")}>
            Compétences
          </button>
          <button onClick={() => router.push("/roadmap")}>
            Parcours
          </button>
        </div>
      </div>

      <div className="fl">
        <span>
          © 2026 PathForge AI. Tous droits réservés.
        </span>
        <span>Orientation professionnelle · ESCO</span>
      </div>
    </footer>
  );
}
