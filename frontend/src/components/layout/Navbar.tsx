"use client";
import { useEffect } from "react";

import { usePathname, useRouter } from "next/navigation";
import { useStudentProfile } from "@/hooks/useStudentProfile";

const pages = [
  ["/", "Découvrir"],
  ["/assistant", "Assistant IA"],
  ["/careers", "Métiers"],
  ["/skills", "Compétences"],
  ["/roadmap", "Parcours"],
  ["/profile", "Profil"],
];

export default function Navbar() {
  const pathname = usePathname();

  useEffect(() => {
    document.body.classList.toggle(
      "inchat",
      pathname === "/assistant"
    );

    return () => {
      document.body.classList.remove("inchat");
    };
  }, [pathname]);
  const router = useRouter();
  const { profile } = useStudentProfile();

  return (
    <>
      <header>
        <div className="brand">
          PathForge{" "}
          <span style={{ fontWeight: 400, fontSize: 18 }}>
            AI
          </span>
        </div>

        <button
          className="secondary"
          id="user"
          onClick={() => router.push("/profile")}
        >
          ◉ {profile.name}
        </button>

        
      </header>

      <nav id="nav">
        {pages.map(([path, label]) => (
          <button
            key={path}
            className={pathname === path ? "on" : ""}
            aria-current={pathname === path ? "page" : undefined}
            onClick={() => router.push(path)}
          >
            {label}
          </button>
        ))}
      </nav>
    </>
  );
}


