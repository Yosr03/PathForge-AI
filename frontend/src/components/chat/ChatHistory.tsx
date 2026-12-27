"use client";

import { useScopedStorage } from "@/components/auth/StorageProvider";
import type { ScopedStorage } from "@/lib/scopedStorage";

import {
  useEffect,
  useState,
  useSyncExternalStore
} from "react";

import {
  Search,
  MoreHorizontal,
  Pencil,
  Trash2
} from "lucide-react";

import {
  subscribeSessions,
  getSessionsSnapshot,
  getServerSessionsSnapshot
} from "@/lib/chatSessions";

import {
  loadConversation,
  conversationTitle
} from "@/lib/conversationHistory";

interface Props {
  activeSessionId: string | null;
  busy: boolean;
  onSelect: (id: string) => void;
  onNew: () => void;
  onClose: () => void;
}

const TITLES_KEY = "pathforge.chat-titles";
const SESSIONS_KEY = "pathforge.chat-sessions";
const EVENT = "pathforge-sessions-updated";

function getTitles(storage: ScopedStorage): Record<string, string> {
  try {
    return JSON.parse(
      storage.getItem(TITLES_KEY) || "{}"
    );
  } catch {
    return {};
  }
}

function titlesSnapshot(storage: ScopedStorage) {
  return JSON.stringify(getTitles(storage));
}

function serverTitlesSnapshot() {
  return "{}";
}

export default function ChatHistory({
  activeSessionId,
  busy,
  onSelect,
  onNew,
  onClose
}: Props) {
  const storage = useScopedStorage();

  const snapshot = useSyncExternalStore(
    subscribeSessions,
    () => getSessionsSnapshot(storage),
    getServerSessionsSnapshot
  );

  const customSnapshot = useSyncExternalStore(
    subscribeSessions,
    () => titlesSnapshot(storage),
    serverTitlesSnapshot
  );

  const sessions: string[] = JSON.parse(snapshot);

  const customTitles: Record<string, string> =
    JSON.parse(customSnapshot);

  const [titles, setTitles] =
    useState<Record<string, string>>({});

  const [search, setSearch] = useState("");

  const [menu, setMenu] = useState<{
    id: string;
    top: number;
    left: number;
  } | null>(null);

  const [editing, setEditing] =
    useState<string | null>(null);

  const [deleting, setDeleting] =
    useState<string | null>(null);

  const [draft, setDraft] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    async function loadTitles() {
      const ids: string[] = JSON.parse(snapshot);

      for (const id of ids) {
        if (controller.signal.aborted) return;

        try {
          const items = await loadConversation(
            id,
            controller.signal
          );

          if (controller.signal.aborted) return;

          setTitles(previous => ({
            ...previous,
            [id]: conversationTitle(
              items[0]?.prompt ?? ""
            )
          }));

        } catch {
          if (!controller.signal.aborted) {
            setTitles(previous => ({
              ...previous,
              [id]: "Conversation indisponible"
            }));
          }
        }
      }
    }

    void loadTitles();

    return () => controller.abort();

  }, [snapshot]);

  useEffect(() => {
    function closeMenu() {
      setMenu(null);
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setMenu(null);
        setEditing(null);
        setDeleting(null);
      }
    }

    window.addEventListener("resize", closeMenu);
    window.addEventListener("scroll", closeMenu, true);
    window.addEventListener("keydown", handleEscape);

    return () => {
      window.removeEventListener("resize", closeMenu);
      window.removeEventListener("scroll", closeMenu, true);
      window.removeEventListener("keydown", handleEscape);
    };
  }, []);

  function titleFor(id: string) {
    return customTitles[id] ||
      titles[id] ||
      "Conversation";
  }

  function saveTitle(id: string) {
    const title = draft.trim();

    if (title) {
      const updated = getTitles(storage);

      updated[id] = title.slice(0, 60);

      storage.setItem(
        TITLES_KEY,
        JSON.stringify(updated)
      );

      window.dispatchEvent(new Event(EVENT));
    }

    setEditing(null);
  }

  function deleteConversation(id: string) {
    const stored: string[] = JSON.parse(
      storage.getItem(SESSIONS_KEY) || "[]"
    );

    const remaining = stored.filter(
      sessionId => sessionId !== id
    );

    storage.setItem(
      SESSIONS_KEY,
      JSON.stringify(remaining)
    );

    const updated = getTitles(storage);

    delete updated[id];

    storage.setItem(
      TITLES_KEY,
      JSON.stringify(updated)
    );

    window.dispatchEvent(new Event(EVENT));

    setDeleting(null);
    setMenu(null);

    if (activeSessionId === id) {
      onNew();
    }
  }

  const filtered = sessions.filter(id =>
    titleFor(id)
      .toLowerCase()
      .includes(search.trim().toLowerCase())
  );

  return (
    <aside className="side left" aria-label="Historique">

      <div className="shead">
        <h3>Historique</h3>

        <button
          className="ico"
          aria-label="Fermer l'historique"
          onClick={onClose}
        >
          «
        </button>
      </div>

      <button
        className="new"
        disabled={busy}
        onClick={onNew}
      >
        ＋ Nouvelle conversation
      </button>

      <div className="history-search">
        <Search size={15}/>

        <input
          aria-label="Rechercher une conversation"
          placeholder="Rechercher..."
          value={search}
          onChange={event =>
            setSearch(event.target.value)
          }
        />
      </div>

      <div className="sidebar-label">
        TES CONVERSATIONS
      </div>

      <div className="conversation-list">

        {filtered.map(id => (
          <div
            key={id}
            className={[
              "history-row",
              activeSessionId === id ? "active" : "",
              menu?.id === id ? "menu-open" : ""
            ].join(" ")}
          >

            <button
              className="history-title"
              title={titleFor(id)}
              disabled={busy}
              aria-current={
                activeSessionId === id
                  ? "true"
                  : undefined
              }
              onClick={() => {
                setMenu(null);
                onSelect(id);
              }}
            >
              {titleFor(id)}
            </button>

            <button
              className="history-more"
              aria-label={`Options : ${titleFor(id)}`}
              aria-expanded={menu?.id === id}
              disabled={busy}
              onClick={event => {
                event.stopPropagation();

                if (menu?.id === id) {
                  setMenu(null);
                  return;
                }

                const rect =
                  event.currentTarget.getBoundingClientRect();

                setMenu({
                  id,
                  top: Math.max(
                    8,
                    Math.min(
                      rect.bottom + 5,
                      window.innerHeight - 112
                    )
                  ),
                  left: Math.max(
                    8,
                    Math.min(
                      rect.right - 175,
                      window.innerWidth - 183
                    )
                  )
                });
              }}
            >
              <MoreHorizontal size={19}/>
            </button>

          </div>
        ))}

        {!filtered.length && (
          <p className="history-empty">
            {search
              ? "Aucune conversation trouvee."
              : "Aucune conversation enregistree."}
          </p>
        )}

      </div>

      {menu && (
        <>
          <div
            className="history-menu-backdrop"
            onClick={() => setMenu(null)}
          />

          <div
            className="history-menu"
            style={{
              top: menu.top,
              left: menu.left
            }}
          >
            <button
              onClick={() => {
                setDraft(titleFor(menu.id));
                setEditing(menu.id);
                setMenu(null);
              }}
            >
              <Pencil size={16}/>
              Renommer
            </button>

            <button
              className="history-delete"
              onClick={() => {
                setDeleting(menu.id);
                setMenu(null);
              }}
            >
              <Trash2 size={16}/>
              Supprimer
            </button>
          </div>
        </>
      )}

      {editing && (
        <div
          className="history-dialog-overlay"
          onClick={() => setEditing(null)}
        >
          <form
            className="history-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="rename-heading"
            onClick={event => event.stopPropagation()}
            onSubmit={event => {
              event.preventDefault();
              saveTitle(editing);
            }}
          >
            <h3 id="rename-heading">
              Renommer la conversation
            </h3>

            <input
              autoFocus
              aria-label="Nouveau titre"
              value={draft}
              maxLength={60}
              onChange={event =>
                setDraft(event.target.value)
              }
            />

            <div className="history-dialog-actions">
              <button
                type="button"
                className="history-cancel"
                onClick={() => setEditing(null)}
              >
                Annuler
              </button>

              <button
                type="submit"
                className="history-save"
                disabled={!draft.trim()}
              >
                Enregistrer
              </button>
            </div>
          </form>
        </div>
      )}

      {deleting && (
        <div
          className="history-dialog-overlay"
          onClick={() => setDeleting(null)}
        >
          <div
            className="history-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-heading"
            onClick={event => event.stopPropagation()}
          >
            <h3 id="delete-heading">
              Supprimer la conversation ?
            </h3>

            <p>
              La conversation <strong>
                {titleFor(deleting)}
              </strong> sera retiree de votre historique local.
            </p>

            <div className="history-dialog-actions">
              <button
                autoFocus
                className="history-cancel"
                onClick={() => setDeleting(null)}
              >
                Annuler
              </button>

              <button
                className="history-confirm-delete"
                onClick={() =>
                  deleteConversation(deleting)
                }
              >
                Supprimer
              </button>
            </div>
          </div>
        </div>
      )}

    </aside>
  );
}
