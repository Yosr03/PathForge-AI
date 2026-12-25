const STORAGE_KEY = "pathforge.chat-sessions";
const SESSION_EVENT = "pathforge-sessions-updated";

export function getStoredSessions(): string[] {
  try {
    const value = JSON.parse(
      localStorage.getItem(STORAGE_KEY) ?? "[]"
    );

    return Array.isArray(value)
      ? value.filter(
          (item): item is string =>
            typeof item === "string" &&
            /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(item)
        )
      : [];
  } catch {
    return [];
  }
}

export function rememberSession(sessionId: string) {
  try {
    const sessions = getStoredSessions();

    const updated = [
      sessionId,
      ...sessions.filter((id) => id !== sessionId),
    ];

    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify(updated)
    );

    window.dispatchEvent(new Event(SESSION_EVENT));
  } catch {
    // Le streaming reste utilisable sans stockage local.
  }
}

export function subscribeSessions(callback: () => void) {
  window.addEventListener(SESSION_EVENT, callback);
  window.addEventListener("storage", callback);

  return () => {
    window.removeEventListener(SESSION_EVENT, callback);
    window.removeEventListener("storage", callback);
  };
}

export function getSessionsSnapshot() {
  return JSON.stringify(getStoredSessions());
}

export function getServerSessionsSnapshot() {
  return "[]";
}
