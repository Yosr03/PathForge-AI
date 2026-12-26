"use client";

import { useAuth } from "@/components/auth/AuthProvider";

import { useEffect, useRef, useState } from "react";



import { useChatStream } from "@/hooks/useChatStream";
import { useStudentProfile } from "@/hooks/useStudentProfile";
import { usePanelPreference } from "@/hooks/usePanelPreference";

import SourceDrawer from "@/components/sources/SourceDrawer";
import HistoricalSourceDrawer from "@/components/sources/HistoricalSourceDrawer";

import ChatHistory from "./ChatHistory";
import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";

import type { ChunkCitation } from "@/types/source";

const suggestions = [
  "Quels métiers pour mon profil ?",
  "Quelles compétences développer ?",
  "Construire mon parcours",
  "Préparer un stage",
];

export default function ChatWindow() {
  const { profile } = useStudentProfile();
  const { user } = useAuth();
  const greetingName = user ? profile.firstName?.trim() : "";


  const {
    activeSessionId,
    isRestoring,
    restoreConversation,


    messages,
    status,
    statusMessage,
    error,
    isStreaming,
    sendMessage,
    stop,
    newChat,
  } = useChatStream();

  const [historyOpen, setHistoryOpen] =
    usePanelPreference("history");



  const [useProfile, setUseProfile] = useState(true);

  const [selectedSource, setSelectedSource] =
    useState<ChunkCitation | null>(null);

  const [historicalSource, setHistoricalSource] =
    useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement>(null);



  const busy = isStreaming || isRestoring;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "instant",
      block: "nearest",
    });
  }, [messages]);

  function clearSources() {
    setSelectedSource(null);
    setHistoricalSource(null);
  }

  function openSource(source: ChunkCitation) {
    setHistoricalSource(null);
    setSelectedSource(source);

    if (window.innerWidth < 901) {
      setHistoryOpen(false);
    }
  }

  function openHistoricalSource(id: string) {
    setSelectedSource(null);
    setHistoricalSource(id);

    if (window.innerWidth < 901) {
      setHistoryOpen(false);
    }
  }

  function handleSend(question: string) {
    if (busy) return;

    clearSources();

    if (!useProfile) {
      void sendMessage(question);
      return;
    }

    const context = [
      `Formation : ${profile.field}`,
      `Compétences : ${profile.skills}`,
      `Projets et stages : ${profile.projects}`,
      `Ambitions : ${profile.goals}`,
    ].join("\n");

    const prefix =
      `Question : ${question}\n\nProfil étudiant :\n`;

    const suffix =
      "\n\nRéponds en français en t'appuyant sur les sources ESCO disponibles.";

    const available =
      2000 - prefix.length - suffix.length;

    if (available <= 0) {
      void sendMessage(question);
      return;
    }

    const prompt =
      prefix + context.slice(0, available) + suffix;

    void sendMessage(question, prompt);
  }

  function handleNewChat() {
    clearSources();
    newChat();

    if (window.innerWidth < 901) {
      setHistoryOpen(false);
    }
  }

  function handleRestore(id: string) {
    if (busy) return;

    clearSources();

    if (window.innerWidth < 901) {
      setHistoryOpen(false);
    }

    void restoreConversation(id);
  }

  function toggleHistory() {
    if (!historyOpen && window.innerWidth < 901) {
    }

    setHistoryOpen(!historyOpen);
  }



  return (
    <div
      className={`app ${historyOpen ? "" : "noL"} noR`}
      id="app"
    >
      {historyOpen && (
        <ChatHistory
          activeSessionId={activeSessionId}
          busy={busy}
          onSelect={handleRestore}
          onNew={handleNewChat}
          onClose={() => setHistoryOpen(false)}
        />
      )}

      {historyOpen && (
        <button
          className="scrim"
          aria-label="Fermer les panneaux"
          onClick={() => {
            setHistoryOpen(false);
          }}
        />
      )}

      <section className="center">
        <div className="bar">
          <button
            className="ico"
            onClick={toggleHistory}
            aria-expanded={historyOpen}
          >
            ☰ Historique
          </button>

          <b>Assistant PathForge</b>

          
        </div>

        <div
          className="thread"
          id="log"
          role="region"
          aria-label="Conversation"
          aria-busy={busy}
        >
          <div className="col">
            {isRestoring ? (
              <p role="status">
                Chargement de la conversation...
              </p>
            ) : messages.length === 0 ? (
              <div className="empty">


                <h2>
                  Que voulez-vous devenir{greetingName ? ", " + greetingName : ""} ?
                </h2>

                <p>
                  Parlons de vos ambitions et de vos compétences.
                </p>

                <div className="chips">
                  {suggestions.map(question => (
                    <button
                      key={question}
                      onClick={() => handleSend(question)}
                    >
                      {question}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map(message => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  onSourceClick={openSource}
                  onHistoricalSourceClick={openHistoricalSource}
                />
              ))
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        {statusMessage && (
          <div className={`chat-status ${status}`} role="status">
            {statusMessage}
          </div>
        )}

        {error && (
          <div className="chat-error" role="alert">
            {error}
          </div>
        )}

        {!isRestoring && (
          <ChatInput
            key={activeSessionId ?? "new"}
            isStreaming={isStreaming}
            useProfile={useProfile}
            onProfileChange={setUseProfile}
            onSend={handleSend}
            onStop={stop}
          />
        )}

        
      </section>

      {(selectedSource || historicalSource) && (
        <div
          className="source-modal-overlay"
          onClick={clearSources}
        >
          <section
            className="source-modal"
            role="dialog"
            aria-label="Document ESCO"
            onClick={event => event.stopPropagation()}
          >
            {selectedSource && (
              <SourceDrawer
                key={selectedSource.chunk_id}
                source={selectedSource}
                onClose={clearSources}
              />
            )}

            {historicalSource && (
              <HistoricalSourceDrawer
                key={historicalSource}
                chunkId={historicalSource}
                onClose={clearSources}
              />
            )}
          </section>
        </div>
      )}
    </div>
  );
}



