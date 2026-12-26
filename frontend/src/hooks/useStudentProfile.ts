"use client";

import { useSyncExternalStore } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { useScopedStorage } from "@/components/auth/StorageProvider";

import {
  DEFAULT_PROFILE,
  type StudentProfile,
} from "@/types/profile";

const STORAGE_KEY = "pathforge.student-profile";
const PROFILE_EVENT = "pathforge-profile-updated";

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener(PROFILE_EVENT, callback);

  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener(PROFILE_EVENT, callback);
  };
}

export function useStudentProfile() {
  const { user } = useAuth();
  const storage = useScopedStorage();

  const initialProfile: StudentProfile = {
    ...DEFAULT_PROFILE,
    firstName: user?.first_name ?? "",
    lastName: user?.last_name ?? "",
    name: user
      ? `${user.first_name} ${user.last_name}`
      : "Invité",
  };

  const defaultSnapshot = JSON.stringify(initialProfile);

  const snapshot = useSyncExternalStore(
    subscribe,
    () => storage.getItem(STORAGE_KEY) ?? defaultSnapshot,
    () => defaultSnapshot
  );

  let profile: StudentProfile = initialProfile;

  try {
    profile = {
      ...initialProfile,
      ...JSON.parse(snapshot),
    };
    profile.name = [profile.lastName, profile.firstName]
      .filter(Boolean).join(" ") || profile.name;
  } catch {
    profile = initialProfile;
  }

  function saveProfile(updated: StudentProfile) {
    storage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        ...updated,
        firstName: updated.firstName.trim(),
        lastName: updated.lastName.trim(),
        name: [updated.lastName.trim(), updated.firstName.trim()]
          .filter(Boolean).join(" "),
      })
    );

    storage.removeItem("pathforge.skill-gap");

    window.dispatchEvent(new Event(PROFILE_EVENT));
  }

  return { profile, saveProfile };
}
