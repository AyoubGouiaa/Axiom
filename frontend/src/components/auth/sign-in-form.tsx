"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";
import { ApiError } from "@/lib/api/client";
import { getMe } from "@/lib/api/auth";
import { useFieldValidation } from "@/lib/auth/use-field-validation";
import {
  validateEmail,
  validatePasswordPresence,
} from "@/lib/auth/validation";
import AuthInput from "./auth-input";
import PasswordInput from "./password-input";
import SocialAuthButtons from "./social-auth-buttons";
import FormError from "./form-error";
import { SpinnerIcon } from "./icons";

const BRIDGE_ERROR =
  "Your account couldn't be confirmed with the Axiom server. Please try again.";

function translateSignInError(error: unknown): string {
  if (error instanceof Error && error.message.includes("Invalid login credentials")) {
    return "The email or password is incorrect.";
  }
  return "We couldn't sign you in. Please check your details and try again.";
}

export default function SignInForm() {
  const router = useRouter();
  const emailRef = useRef<HTMLInputElement | null>(null);
  const passwordRef = useRef<HTMLInputElement | null>(null);

  const email = useFieldValidation(validateEmail);
  const password = useFieldValidation(validatePasswordPresence);

  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setSubmitError(null);

    const emailErr = email.validateNow();
    if (emailErr) {
      emailRef.current?.focus();
      return;
    }
    const passwordErr = password.validateNow();
    if (passwordErr) {
      passwordRef.current?.focus();
      return;
    }

    setSubmitting(true);
    try {
      const client = getSupabaseBrowserClient();
      const { data, error } = await client.auth.signInWithPassword({
        email: email.value.trim(),
        password: password.value,
      });
      if (error) throw error;

      const session = data.session;
      if (!session) throw new Error("NO_SESSION");

      await getMe(session.access_token);
    } catch (error) {
      if (error instanceof ApiError) {
        // Supabase authenticated, but FastAPI rejected the token. Drop the
        // session so the user is not left in a half-authenticated state.
        await getSupabaseBrowserClient().auth.signOut().catch(() => {});
        setSubmitError(error.message !== "Request failed with status 401." ? error.message : BRIDGE_ERROR);
        return;
      }
      if (error instanceof Error && error.message === "NO_SESSION") {
        setSubmitError("We couldn't start a session. Please try again.");
        return;
      }
      setSubmitError(translateSignInError(error));
      return;
    } finally {
      setSubmitting(false);
    }

    router.push("/dashboard");
    router.refresh();
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
      <FormError message={submitError} />

      <div className="flex flex-col gap-4">
        <AuthInput
          id="signin-email"
          label="Email address"
          type="email"
          inputMode="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email.value}
          onChange={email.handleChange}
          onBlur={email.handleBlur}
          inputRef={emailRef}
          error={email.error}
          showValid={email.touched && email.isValid}
          disabled={submitting}
        />
        <PasswordInput
          id="signin-password"
          label="Password"
          autoComplete="current-password"
          placeholder="Your password"
          value={password.value}
          onChange={password.handleChange}
          onBlur={password.handleBlur}
          inputRef={passwordRef}
          error={password.error}
          showValid={password.touched && password.isValid}
          disabled={submitting}
        />
      </div>

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-sans text-base font-medium text-bg-primary transition-colors duration-200 hover:bg-accent-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-70"
      >
        {submitting ? (
          <>
            <SpinnerIcon className="h-4.5 w-4.5 animate-spin" />
            Signing in...
          </>
        ) : (
          "Sign In"
        )}
      </button>

      <div className="flex items-center gap-4" aria-hidden="true">
        <span className="h-px flex-1 bg-bg-muted" />
        <span className="font-sans text-xs uppercase tracking-wider text-text-tertiary">
          or
        </span>
        <span className="h-px flex-1 bg-bg-muted" />
      </div>

      <SocialAuthButtons disabled />
    </form>
  );
}
