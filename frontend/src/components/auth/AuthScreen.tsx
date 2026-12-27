"use client";

import { useState, type FormEvent } from "react";
import { useAuth } from "./AuthProvider";

export default function AuthScreen() {
  const {
    login,
    register,
    continueAsGuest,
    busy,
    error,
    clearError,
  } = useAuth();

  const [mode, setMode] =
    useState<"login" | "register">("login");

  const [lastName, setLastName] = useState("");
  const [firstName, setFirstName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [success, setSuccess] = useState(false);

  const isRegister = mode === "register";


  function changeMode(next: "login" | "register") {
    setSuccess(false);
    setMode(next);
    setPassword("");
    clearError();
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (busy) return;

    setSuccess(false);

    if (isRegister) {
      const created = await register({
        last_name: lastName.trim(),
        first_name: firstName.trim(),
        email: email.trim(),
        password,
      });

      if (created) {
        setLastName("");
        setFirstName("");
        setPassword("");
        setSuccess(true);
      }
    } else {
      await login({
        email: email.trim(),
        password,
      });
    }
  }

  return (
    <div
      id="auth"
      role="dialog"
      aria-modal="true"
      aria-labelledby="at"
    >
      <div className="ab">
        <div className="fb">PathForge AI</div>

        <h2>
          Trouvez votre voie, une étape à la fois.
        </h2>
      </div>

      <div className="af">
        <form
          onSubmit={handleSubmit}
          aria-busy={busy}
        >
          <h2 id="at">
            {isRegister ? "Créer un compte" : "Bon retour"}
          </h2>

          <div className="tabs">
            <button
              type="button"
              className={!isRegister ? "on" : ""}
              aria-pressed={!isRegister}
              disabled={busy}
              onClick={() => changeMode("login")}
            >
              Se connecter
            </button>

            <button
              type="button"
              className={isRegister ? "on" : ""}
              aria-pressed={isRegister}
              disabled={busy}
              onClick={() => changeMode("register")}
            >
              Créer un compte
            </button>
          </div>

          {isRegister && (
            <div className="auth-name-row">
              <div className="auth-field">
                <label htmlFor="auth-last-name">Nom</label>
                <input
                  id="auth-last-name"
                  autoComplete="family-name"
                  value={lastName}
                  onChange={event => setLastName(event.target.value)}
                  required
                  maxLength={100}
                  disabled={busy}
                />
              </div>

              <div className="auth-field">
                <label htmlFor="auth-first-name">Prénom</label>
                <input
                  id="auth-first-name"
                  autoComplete="given-name"
                  value={firstName}
                  onChange={event => setFirstName(event.target.value)}
                  required
                  maxLength={100}
                  disabled={busy}
                />
              </div>
            </div>
          )}

          <label htmlFor="auth-email">
            Adresse e-mail
          </label>

          <input
            id="auth-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={event =>
              setEmail(event.target.value)
            }
            required
            maxLength={254}
            disabled={busy}
          />

          <label htmlFor="auth-password">
            Mot de passe
          </label>

          <input
            id="auth-password"
            type="password"
            autoComplete={
              isRegister
                ? "new-password"
                : "current-password"
            }
            value={password}
            onChange={event =>
              setPassword(event.target.value)
            }
            required
            minLength={isRegister ? 8 : 1}
            maxLength={128}
            disabled={busy}
          />

          {success && !error && (
            <p className="auth-success-message" role="status">
              Compte créé avec succès !
            </p>
          )}

          <p id="err" role="alert">
            {error}
          </p>

          <button
            type="submit"
            className="cta"
            disabled={busy}
          >
            {busy
              ? "Veuillez patienter..."
              : isRegister
                ? "Créer un compte"
                : "Se connecter"}
          </button>

          <button
            type="button"
            className="secondary"
            disabled={busy}
            onClick={() => void continueAsGuest()}
          >
            Continuer en tant qu’invité
          </button>
        </form>
      </div>
    </div>
  );
}

