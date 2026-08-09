"use client";

import { useState } from "react";
import type { Ref } from "react";
import AuthInput from "./auth-input";
import { EyeIcon, EyeOffIcon } from "./icons";

type PasswordInputProps = {
  id: string;
  label?: string;
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
  inputRef?: Ref<HTMLInputElement>;
  autoComplete: "current-password" | "new-password";
  placeholder?: string;
  error?: string | null;
  showValid?: boolean;
  disabled?: boolean;
  describedBy?: string;
};

export default function PasswordInput({
  id,
  label = "Password",
  value,
  onChange,
  onBlur,
  inputRef,
  autoComplete,
  placeholder,
  error,
  showValid = false,
  disabled = false,
  describedBy,
}: PasswordInputProps) {
  const [show, setShow] = useState(false);

  return (
    <AuthInput
      id={id}
      label={label}
      type={show ? "text" : "password"}
      value={value}
      onChange={onChange}
      onBlur={onBlur}
      inputRef={inputRef}
      autoComplete={autoComplete}
      placeholder={placeholder}
      error={error}
      showValid={showValid}
      disabled={disabled}
      describedBy={describedBy}
      trailing={
        <button
          type="button"
          onClick={() => setShow((current) => !current)}
          aria-label={show ? "Hide password" : "Show password"}
          aria-pressed={show}
          className="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-text-tertiary transition-colors duration-200 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          {show ? <EyeOffIcon className="h-5 w-5" /> : <EyeIcon className="h-5 w-5" />}
        </button>
      }
    />
  );
}
