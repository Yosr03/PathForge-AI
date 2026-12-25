"use client";

import {
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";

interface ChatInputProps {
  isStreaming: boolean;
  useProfile: boolean;
  onProfileChange: (value: boolean) => void;
  onSend: (message: string) => void;
  onStop: () => void;
}

export default function ChatInput({
  isStreaming,
  useProfile,
  onProfileChange,
  onSend,
  onStop,
}: ChatInputProps) {
  const [value, setValue] = useState("");

  function submitMessage() {
    const question = value.trim();

    if (isStreaming || question.length < 3) return;

    onSend(question);
    setValue("");
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    submitMessage();
  }

  function handleKeyDown(
    event: KeyboardEvent<HTMLTextAreaElement>
  ) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      submitMessage();
    }
  }

  return (
    <>
      <form className="composer" onSubmit={handleSubmit}>
        <textarea
          id="prompt"
          aria-label="Votre question"
          placeholder="Posez votre question…"
          rows={1}
          maxLength={2000}
          value={value}
          disabled={isStreaming}
          onChange={event => {
            setValue(event.target.value);
            event.target.style.height = "auto";
            event.target.style.height =
              Math.min(event.target.scrollHeight, 150) + "px";
          }}
          onKeyDown={handleKeyDown}
        />

        {isStreaming ? (
          <button
            type="button"
            className="cta"
            onClick={onStop}
            aria-label="Arrêter la génération"
          >
            ■
          </button>
        ) : (
          <button
            type="submit"
            className="cta"
            disabled={value.trim().length < 3}
            aria-label="Envoyer"
          >
            ↑
          </button>
        )}
      </form>

      <div className="composer-options">
        <button
          className={`ico profile-option ${useProfile ? "selected-profile" : ""}`}
          aria-pressed={useProfile}
          disabled={isStreaming}
          onClick={() => onProfileChange(!useProfile)}
        >
          {useProfile ? "✓" : "○"} Mon profil
        </button>

        {value.length > 1800 && (
          <span className="tiny">{value.length}/2000</span>
        )}
      </div>
    </>
  );
}
