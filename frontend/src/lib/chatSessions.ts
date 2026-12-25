import type { ScopedStorage } from "@/lib/scopedStorage";

const STORAGE_KEY = "pathforge.chat-sessions";
const SESSION_EVENT = "pathforge-sessions-updated";

export function getStoredSessions(storage: ScopedStorage): string[] {
  try {
    const value = JSON.parse(
      storage.getItem(STORAGE_KEY) ?? "[]"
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

export function rememberSession(storage: ScopedStorage, sessionId: string) {
  try {
    const sessions = getStoredSessions(storage);

    const updated = [
      sessionId,
      ...sessions.filter((id) => id !== sessionId),
    ];

    storage.setItem(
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
  window.addEventListener("pathforge-storage-updated", callback);

  return () => {
    window.removeEventListener(SESSION_EVENT, callback);
    window.removeEventListener("storage", callback);
    window.removeEventListener("pathforge-storage-updated", callback);
  };
}

export function getSessionsSnapshot(storage: ScopedStorage) {
  return JSON.stringify(getStoredSessions(storage));
}

export function getServerSessionsSnapshot() {
  return "[]";
}
