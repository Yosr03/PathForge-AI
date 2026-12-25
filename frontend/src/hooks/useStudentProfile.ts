
"use client";

import { useSyncExternalStore } from "react";
import {
  DEFAULT_PROFILE,
  type StudentProfile,
} from "@/types/profile";

const STORAGE_KEY = "pathforge.student-profile";
const PROFILE_EVENT = "pathforge-profile-updated";

const defaultSnapshot = JSON.stringify(DEFAULT_PROFILE);

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener(PROFILE_EVENT, callback);

  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(PROFILE_EVENT, callback);
  };
}

function getSnapshot() {
  return localStorage.getItem(STORAGE_KEY) ?? defaultSnapshot;
}

function getServerSnapshot() {
  return defaultSnapshot;
}

export function useStudentProfile() {
  const snapshot = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getServerSnapshot
  );

  let profile: StudentProfile = DEFAULT_PROFILE;

  try {
    profile = {
      ...DEFAULT_PROFILE,
      ...JSON.parse(snapshot),
    };
  } catch {
    profile = DEFAULT_PROFILE;
  }

  function saveProfile(updated: StudentProfile) {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify(updated)
    );

    window.dispatchEvent(new Event(PROFILE_EVENT));
  }

  return { profile, saveProfile };
}
