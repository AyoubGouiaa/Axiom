"use client";

import {
  useEffect,
  useImperativeHandle,
  useRef,
  type FormEvent,
  type KeyboardEvent,
  type Ref,
} from "react";
import { SendIcon, StopIcon } from "./icons";

const MAX_HEIGHT = 180;

/**
 * Grow the textarea to fit its content up to `MAX_HEIGHT`, then scroll.
 *
 * `overflowY` is switched to "auto" only when the content exceeds the maximum
 * — keeping it always-on produced a phantom scrollbar at one line (the set
 * height excluded the 1px border, leaving ~2px of overflow).
 */
const resize = (el: HTMLTextAreaElement) => {
  el.style.height = "auto";
  const contentHeight = el.scrollHeight;
  el.style.height = `${Math.min(contentHeight, MAX_HEIGHT)}px`;
  el.style.overflowY = contentHeight > MAX_HEIGHT ? "auto" : "hidden";
};

export type IdeaComposerHandle = {
  focus: () => void;
};

type IdeaComposerProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit?: (value: string) => void;
  textareaRef?: Ref<IdeaComposerHandle>;
  placeholder?: string;
  disabled?: boolean;
  /** A workflow is running — the send button becomes a Stop/Cancel button. */
  running?: boolean;
  /** A cancellation is in flight — the Stop button is disabled/spinner. */
  stopping?: boolean;
  onStop?: () => void;
};

export default function IdeaComposer({
  value,
  onChange,
  onSubmit,
  textareaRef,
  placeholder = "Describe your project idea…",
  disabled = false,
  running = false,
  stopping = false,
  onStop,
}: IdeaComposerProps) {
  const innerRef = useRef<HTMLTextAreaElement>(null);

  useImperativeHandle(
    textareaRef,
    () => ({
      focus: () => innerRef.current?.focus(),
    }),
    []
  );

  useEffect(() => {
    const el = innerRef.current;
    if (!el) return;
    resize(el);
  }, [value]);

  useEffect(() => {
    const onWindowResize = () => {
      const el = innerRef.current;
      if (!el) return;
      resize(el);
    };
    window.addEventListener("resize", onWindowResize);
    return () => window.removeEventListener("resize", onWindowResize);
  }, []);

  const showStop = running || stopping;

  const submit = () => {
    const text = value.trim();
    if (!text || !onSubmit || showStop) return;
    onSubmit(text);
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    submit();
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      submit();
    }
  };

  const empty = value.trim().length === 0;

  return (
    <form onSubmit={handleSubmit} className="relative">
      <textarea
        ref={innerRef}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        rows={1}
        placeholder={placeholder}
        aria-label={placeholder}
        disabled={disabled}
        className="composer-scroll w-full resize-none rounded-2xl border border-bg-muted bg-bg-warm/70 py-4 pl-5 pr-14 font-sans text-[15px] leading-relaxed text-text-primary shadow-warm backdrop-blur-sm transition-shadow duration-300 placeholder:text-text-tertiary/70 focus:border-accent/40 focus:outline-none focus:ring-4 focus:ring-accent/10 disabled:opacity-60"
        style={{ maxHeight: MAX_HEIGHT, overflowX: "hidden" }}
      />
      {showStop ? (
        <button
          type="button"
          onClick={onStop}
          disabled={stopping || !onStop}
          aria-label={stopping ? "Stopping…" : "Stop generation"}
          title="Stop"
          className="absolute right-2.5 bottom-2.5 flex h-9 w-9 items-center justify-center rounded-full bg-error text-bg-primary transition-colors duration-200 hover:bg-error-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-error focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-error"
        >
          {stopping ? (
            <svg
              aria-hidden="true"
              className="h-4 w-4 animate-spin"
              viewBox="0 0 24 24"
              fill="none"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="3"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
          ) : (
            <StopIcon className="h-4 w-4" />
          )}
        </button>
      ) : (
        <button
          type="submit"
          disabled={empty || disabled}
          aria-label={disabled ? "Creating project…" : "Start project"}
          className="absolute right-2.5 bottom-2.5 flex h-9 w-9 items-center justify-center rounded-full bg-accent text-bg-primary transition-colors duration-200 hover:bg-accent-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-30 disabled:hover:bg-accent"
        >
          {disabled ? (
            <svg
              aria-hidden="true"
              className="h-4 w-4 animate-spin"
              viewBox="0 0 24 24"
              fill="none"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="3"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
          ) : (
            <SendIcon className="h-4 w-4" />
          )}
        </button>
      )}
    </form>
  );
}
