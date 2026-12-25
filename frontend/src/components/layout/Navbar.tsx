"use client";

import { useEffect, useState, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ChevronDown, LogOut, LogIn } from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";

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
  const router = useRouter();

  const { user, busy, error, logout, openAuth } = useAuth();

  const [opened, setOpened] = useState(false);
  const accountRef = useRef<HTMLDivElement>(null);

  const fullName = user
    ? `${user.first_name} ${user.last_name}`
    : "Invité";

  useEffect(() => {
    document.body.classList.toggle(
      "inchat",
      pathname === "/assistant"
    );

    return () => {
      document.body.classList.remove("inchat");
    };
  }, [pathname]);

  useEffect(() => {
    function handleOutside(event: PointerEvent) {
      if (
        event.target instanceof Node &&
        !accountRef.current?.contains(event.target)
      ) {
        setOpened(false);
      }
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpened(false);
      }
    }

    document.addEventListener("pointerdown", handleOutside);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("pointerdown", handleOutside);
      document.removeEventListener("keydown", handleEscape);
    };
  }, []);

  return (
    <>
      <header>
        <div className="brand">
          PathForge{" "}
          <span style={{ fontWeight: 400, fontSize: 18 }}>
            AI
          </span>
        </div>

        <div className="account-wrapper" ref={accountRef}>
          <button
            className="secondary account-trigger"
            id="user"
            aria-expanded={opened}
            aria-controls="account-dropdown"
            onClick={() => setOpened(previous => !previous)}
          >
            <span aria-hidden="true">◉</span>
            <span className="account-name">{fullName}</span>
            <ChevronDown
              size={14}
              className={opened ? "account-chevron open" : "account-chevron"}
            />
          </button>

          {opened && (
            <div
              className="account-dropdown"
              id="account-dropdown"
            >
              {user ? (
                <>
                  <div className="account-details">
                    <strong>{fullName}</strong>
                    <small>{user.email}</small>
                  </div>

                  <button
                    className="account-action account-logout"
                    disabled={busy}
                    onClick={() => void logout()}
                  >
                    <LogOut size={17} />
                    {busy ? "Déconnexion..." : "Se déconnecter"}
                  </button>

                  {error && (
                    <p className="account-error" role="alert">
                      {error}
                    </p>
                  )}
                </>
              ) : (
                <button
                  className="account-action"
                  disabled={busy}
                  onClick={openAuth}
                >
                  <LogIn size={17} />
                  Se connecter
                </button>
              )}
            </div>
          )}
        </div>
      </header>

      <nav id="nav">
        {pages.map(([path, label]) => (
          <button
            key={path}
            className={pathname === path ? "on" : ""}
            aria-current={pathname === path ? "page" : undefined}
            onClick={() => {
              setOpened(false);
              router.push(path);
            }}
          >
            {label}
          </button>
        ))}
      </nav>
    </>
  );
}
