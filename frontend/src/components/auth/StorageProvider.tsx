"use client";

import {
  createContext,
  useContext,
  useState,
  type ReactNode,
} from "react";

import {
  createScopedStorage,
  type ScopedStorage,
} from "@/lib/scopedStorage";

const StorageContext =
  createContext<ScopedStorage | null>(null);

export function StorageProvider({
  userId,
  children,
}: {
  userId: string | null;
  children: ReactNode;
}) {
  const [storage] = useState(
    () => createScopedStorage(userId)
  );

  return (
    <StorageContext.Provider value={storage}>
      {children}
    </StorageContext.Provider>
  );
}

export function useScopedStorage() {
  const storage = useContext(StorageContext);

  if (!storage) {
    throw new Error("StorageProvider is missing.");
  }

  return storage;
}
