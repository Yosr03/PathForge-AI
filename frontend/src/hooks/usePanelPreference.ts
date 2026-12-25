"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";

import { useSyncExternalStore } from "react";

const EVENT = "pathforge-panels-updated";

function subscribe(callback: () => void) {
  window.addEventListener(EVENT, callback);
  window.addEventListener("storage", callback);
  window.addEventListener("pathforge-storage-updated", callback);
  window.addEventListener("resize", callback);

  return () => {
    window.removeEventListener(EVENT, callback);
    window.removeEventListener("storage", callback);
    window.removeEventListener("pathforge-storage-updated", callback);
    window.removeEventListener("resize", callback);
  };
}

export function usePanelPreference(
  panel: "history" | "sources"
) {
  const storage = useScopedStorage();

  function getKey() {
    const mobile = window.innerWidth < 901;

    return `pathforge.panel.${panel}.${mobile ? "mobile" : "desktop"}`;
  }

  function getSnapshot() {
    try {
      const value = storage.getItem(getKey());

      if (value !== null) return value === "true";
    } catch {
      // Stockage local indisponible.
    }

    return window.innerWidth >= 901;
  }

  const opened = useSyncExternalStore(
    subscribe,
    getSnapshot,
    () => false
  );

  function setOpened(value: boolean) {
    try {
      storage.setItem(getKey(), String(value));
      window.dispatchEvent(new Event(EVENT));
    } catch {
      // Le stockage local est requis pour cette préférence.
    }
  }

  return [opened, setOpened] as const;
}

