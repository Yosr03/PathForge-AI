"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
  type ReactNode,
} from "react";

import {
  getCurrentUser,
  loginUser,
  registerUser,
  logoutUser,
  ApiError,
} from "@/services/api";

import type {
  AuthUser,
  LoginRequest,
  RegisterRequest,
} from "@/types/auth";

type AuthStatus =
  | "loading"
  | "anonymous"
  | "guest"
  | "authenticated";

interface AuthContextValue {
  user: AuthUser | null;
  status: AuthStatus;
  busy: boolean;
  error: string | null;
  login: (payload: LoginRequest) => Promise<void>;
  register: (payload: RegisterRequest) => Promise<boolean>;
  logout: () => Promise<void>;
  continueAsGuest: () => Promise<void>;
  openAuth: () => void;
  clearError: () => void;
}

const AuthContext =
  createContext<AuthContextValue | null>(null);

export function AuthProvider({
  children,
}: {
  children: ReactNode;
}) {
  const [user, setUser] =
    useState<AuthUser | null>(null);

  const [status, setStatus] =
    useState<AuthStatus>("loading");

  const [busy, setBusy] = useState(false);

  const [error, setError] =
    useState<string | null>(null);

  const pending = useRef(false);

  useEffect(() => {
    const controller = new AbortController();

    getCurrentUser(controller.signal)
      .then(currentUser => {
        if (controller.signal.aborted) return;

        setUser(currentUser);
        setStatus("authenticated");
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;

        setUser(null);
        setStatus("anonymous");

        if (!(err instanceof ApiError && err.status === 401)) {
          setError("Impossible de verifier votre session.");
        }
      });

    return () => controller.abort();
  }, []);

  async function execute(
    action: () => Promise<void>
  ) {
    if (pending.current) return;

    pending.current = true;
    setBusy(true);
    setError(null);

    try {
      await action();
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 401) {
          setError("Adresse e-mail ou mot de passe incorrect.");
        } else if (err.status === 409) {
          setError("Cette adresse e-mail est deja utilisee.");
        } else if (err.status === 422) {
          setError("Veuillez verifier les informations saisies.");
        } else {
          setError("Impossible de terminer cette operation.");
        }
      } else {
        setError("Impossible de joindre le serveur.");
      }
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  async function login(payload: LoginRequest) {
    await execute(async () => {
      const response = await loginUser(payload);

      setUser(response.user);
      setStatus("authenticated");
    });
  }

  async function register(payload: RegisterRequest) {
    let success = false;

    await execute(async () => {
      await registerUser(payload);
      success = true;
    });

    return success;
  }

  async function logout() {
    await execute(async () => {
      await logoutUser();

      setUser(null);
      setStatus("anonymous");
    });
  }

  async function continueAsGuest() {
    await execute(async () => {
      await logoutUser();

      setUser(null);
      setStatus("guest");
    });
  }

  function openAuth() {
    if (pending.current || user) return;

    setError(null);
    setStatus("anonymous");
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        status,
        busy,
        error,
        login,
        register,
        logout,
        continueAsGuest,
        openAuth,
        clearError: () => setError(null),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used inside AuthProvider."
    );
  }

  return context;
}
