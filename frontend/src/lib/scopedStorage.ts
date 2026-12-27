export function createScopedStorage(userId: string | null) {
  const memory = new Map<string, string>();

  function scopedKey(key: string) {
    return `pathforge.account.${userId}.${key}`;
  }

  return {
    getItem(key: string): string | null {
      if (!userId) {
        return memory.get(key) ?? null;
      }

      try {
        return window.localStorage.getItem(scopedKey(key));
      } catch {
        return memory.get(key) ?? null;
      }
    },

    setItem(key: string, value: string): void {
      if (!userId) {
        memory.set(key, value);
      } else {
        try {
          window.localStorage.setItem(scopedKey(key), value);
        } catch {
          memory.set(key, value);
        }
      }

      window.dispatchEvent(
        new Event("pathforge-storage-updated")
      );
    },

    removeItem(key: string): void {
      memory.delete(key);

      if (userId) {
        try {
          window.localStorage.removeItem(scopedKey(key));
        } catch {
          // Storage unavailable.
        }
      }

      window.dispatchEvent(
        new Event("pathforge-storage-updated")
      );
    },
  };
}

export type ScopedStorage =
  ReturnType<typeof createScopedStorage>;
