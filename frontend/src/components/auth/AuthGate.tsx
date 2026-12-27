"use client";

import type { ReactNode } from "react";
import { useAuth } from "./AuthProvider";
import { StorageProvider } from "./StorageProvider";
import AuthScreen from "./AuthScreen";

export default function AuthGate({
  children,
}: {
  children: ReactNode;
}) {
  const { status, user } = useAuth();

  if (status === "loading") {
    return (
      <div className="auth-loading" role="status">
        <div className="brand">PathForge AI</div>
        <p>Chargement...</p>
      </div>
    );
  }

  if (status === "anonymous") {
    return <AuthScreen />;
  }

  return (
    <StorageProvider
      key={user?.id ?? "guest"}
      userId={user?.id ?? null}
    >
      {children}
    </StorageProvider>
  );
}
