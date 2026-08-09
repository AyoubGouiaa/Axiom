"use client";

import type { ReactNode, Ref } from "react";
import { CheckIcon } from "./icons";

type AuthInputProps = {
  id: string;
  label: string;
  type?: "text" | "email" | "password";
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
  inputRef?: Ref<HTMLInputElement>;
  autoComplete?: string;
  placeholder?: string;
  inputMode?: "email" | "text" | "search" | "tel" | "url" | "numeric" | "decimal";
  error?: string | null;
  showValid?: boolean;
  disabled?: boolean;
  trailing?: ReactNode;
  describedBy?: string;
};

export default function AuthInput({
  id,
  label,
  type = "text",
  value,
  onChange,
  onBlur,
  inputRef,
  autoComplete,
  placeholder,
  inputMode,
  error,
  showValid = false,
  disabled = false,
  trailing,
  describedBy,
}: AuthInputProps) {
  const showError = Boolean(error);

  const describedIds = [
    ...(showError ? [`${id}-error`] : []),
    ...(describedBy ? [describedBy] : []),
  ];

  const stateClasses = showError
    ? "border-error/70 hover:border-error focus:border-error focus:ring-error/15"
    : "border-bg-muted hover:border-text-tertiary/50 focus:border-accent focus:ring-accent/15";

  const inputClasses = [
    "h-12 w-full rounded-xl border bg-bg-primary/80 px-4 font-sans text-base text-text-primary outline-none transition-colors duration-200 placeholder:text-text-tertiary/70",
    "disabled:cursor-not-allowed disabled:opacity-60",
    trailing ? "pr-12" : "pr-10",
    stateClasses,
  ].join(" ");

  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="font-sans text-sm font-medium text-text-primary">
        {label}
      </label>
      <div className="relative">
        <input
          ref={inputRef}
          id={id}
          type={type}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onBlur={onBlur}
          autoComplete={autoComplete}
          placeholder={placeholder}
          inputMode={inputMode}
          disabled={disabled}
          aria-invalid={showError || undefined}
          aria-describedby={describedIds.length > 0 ? describedIds.join(" ") : undefined}
          className={inputClasses}
        />
        {showValid && !showError && value !== "" && (
          <span
            className={`pointer-events-none absolute top-1/2 -translate-y-1/2 text-success ${
              trailing ? "right-11" : "right-3.5"
            }`}
          >
            <CheckIcon className="h-5 w-5" />
          </span>
        )}
        {trailing}
      </div>
      {showError && (
        <p id={`${id}-error`} role="alert" className="font-sans text-[13px] text-error">
          {error}
        </p>
      )}
    </div>
  );
}
