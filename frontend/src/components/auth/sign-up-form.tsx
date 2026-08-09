"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";
import { ApiError } from "@/lib/api/client";
import { getMe } from "@/lib/api/auth";
import { useFieldValidation } from "@/lib/auth/use-field-validation";
import {
  validateEmail,
  validateFullName,
  validatePasswordRequirements,
} from "@/lib/auth/validation";
import AuthInput from "./auth-input";
import PasswordInput from "./password-input";
import PasswordRequirements from "./password-requirements";
import SocialAuthButtons from "./social-auth-buttons";
import FormError from "./form-error";
import { ArrowLeftIcon, CheckIcon, SpinnerIcon } from "./icons";

const BRIDGE_ERROR =
  "Your account couldn't be confirmed with the Axiom server. Please try again.";

function translateSignUpError(error: unknown): string {
  if (error instanceof Error && error.message.includes("User already registered")) {
    return "An account with this email already exists.";
  }
  return "We couldn't create your account. Please try again.";
}

type SignUpFormProps = {
  onSignIn: () => void;
};

export default function SignUpForm({ onSignIn }: SignUpFormProps) {
  const router = useRouter();
  const nameRef = useRef<HTMLInputElement | null>(null);
  const emailRef = useRef<HTMLInputElement | null>(null);
  const passwordRef = useRef<HTMLInputElement | null>(null);

  const fullName = useFieldValidation(validateFullName);
  const email = useFieldValidation(validateEmail);
  const password = useFieldValidation(validatePasswordRequirements);

  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  if (successMessage) {
    return (
      <div className="flex flex-col items-center gap-5 py-4 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-success-soft text-success">
          <CheckIcon className="h-6 w-6" />
        </span>
        <div>
          <h2 className="font-serif text-2xl font-medium italic text-text-primary">
            Check your email
          </h2>
          <p className="mt-2 font-sans text-sm leading-relaxed text-text-secondary">
            {successMessage}
          </p>
        </div>
        <div className="mt-1 flex w-full flex-col gap-3">
          <button
            type="button"
            onClick={onSignIn}
            className="inline-flex h-12 w-full items-center justify-center rounded-xl bg-accent font-sans text-base font-medium text-bg-primary transition-colors duration-200 hover:bg-accent-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
          >
            Sign in
          </button>
          <Link
            href="/"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl py-1 font-sans text-sm text-text-tertiary transition-colors duration-200 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            <ArrowLeftIcon className="h-4 w-4" />
            Back to home
          </Link>
        </div>
      </div>
    );
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;
    setSubmitError(null);

    const nameErr = fullName.validateNow();
    if (nameErr) {
      nameRef.current?.focus();
      return;
    }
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
      const { data, error } = await client.auth.signUp({
        email: email.value.trim(),
        password: password.value,
        options: {
          data: {
            full_name: fullName.value.trim(),
          },
          emailRedirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) throw error;
      if (data.session) {
        try {
          await getMe(data.session.access_token);
        } catch (e) {
          if (e instanceof ApiError) {
            // Supabase created a session, but FastAPI rejected the token.
            // Drop the session so we don't leave a half-authenticated user.
            await client.auth.signOut().catch(() => {});
            setSubmitError(e.message !== "Request failed with status 401." ? e.message : BRIDGE_ERROR);
            return;
          }
          throw e;
        }
        router.push("/dashboard");
        router.refresh();
      } else {
        setSuccessMessage(
          "We sent you a confirmation link. Check your email to finish creating your account."
        );
      }
    } catch (error) {
      setSubmitError(translateSignUpError(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-4">
      <FormError message={submitError} />

      <div className="flex flex-col gap-4">
        <AuthInput
          id="signup-name"
          label="Full name"
          type="text"
          autoComplete="name"
          placeholder="Ayoub Gouiaa"
          value={fullName.value}
          onChange={fullName.handleChange}
          onBlur={fullName.handleBlur}
          inputRef={nameRef}
          error={fullName.error}
          showValid={fullName.touched && fullName.isValid}
          disabled={submitting}
        />
        <AuthInput
          id="signup-email"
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
        <div className="flex flex-col gap-1">
          <PasswordInput
            id="signup-password"
            label="Password"
            autoComplete="new-password"
            placeholder="Create a strong password"
            value={password.value}
            onChange={password.handleChange}
            onBlur={password.handleBlur}
            inputRef={passwordRef}
            error={password.error}
            showValid={password.touched && password.isValid}
            describedBy="signup-password-requirements"
            disabled={submitting}
          />
          <PasswordRequirements
            password={password.value}
            id="signup-password-requirements"
          />
        </div>

      </div>

      <button
        type="submit"
        disabled={submitting}
        className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-accent font-sans text-base font-medium text-bg-primary transition-colors duration-200 hover:bg-accent-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-70"
      >
        {submitting ? (
          <>
            <SpinnerIcon className="h-4.5 w-4.5 animate-spin" />
            Creating account...
          </>
        ) : (
          "Create account"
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
