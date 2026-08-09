"use client";

import { useState } from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import AxiomLogo from "@/components/logo/axiom-logo";
import { isSupabaseConfigured } from "@/lib/supabase/browser";
import SignInForm from "./sign-in-form";
import SignUpForm from "./sign-up-form";
import { AuthModeTabs } from "./auth-mode-switch";
import type { AuthMode } from "./auth-mode-switch";
import { ArrowLeftIcon } from "./icons";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export default function AuthPage() {
  const [mode, setMode] = useState<AuthMode>("signin");
  const reduced = useReducedMotion() === true;

  if (!isSupabaseConfigured()) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center px-6 py-16">
        <div className="w-full max-w-md rounded-2xl border border-bg-muted/70 bg-bg-primary/85 p-8 text-center shadow-warm">
          <AxiomLogo size={40} variant="static" />
          <h1 className="mt-6 font-serif text-3xl font-medium italic text-text-primary">
            Authentication is not configured yet
          </h1>
          <p className="mt-3 font-sans text-sm text-text-secondary">
            Add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY to your
            environment to enable signing in.
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center px-6 py-10 sm:py-12">
      <Link
        href="/"
        className="absolute left-6 top-6 inline-flex items-center gap-1.5 rounded-md px-2 py-1 font-sans text-sm text-text-tertiary transition-colors duration-200 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent sm:left-8 sm:top-8"
      >
        <ArrowLeftIcon className="h-4 w-4" />
        Back to home
      </Link>

      <div className="w-full max-w-[440px]">
        <div className="mb-6 flex items-center justify-center gap-3.5 text-text-primary">
          <AxiomLogo size={44} variant="static" />
          <span className="font-sans text-lg font-medium uppercase tracking-[0.45em] text-text-primary">
            AXIOM
          </span>
        </div>

        <motion.div
          key={mode}
          initial={reduced ? false : { opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.45, ease: EASE }}
        >
          <div className="rounded-2xl border border-bg-muted/70 bg-bg-primary/85 p-6 shadow-warm backdrop-blur-md sm:p-7">
            <AuthModeTabs mode={mode} onSwitch={setMode} />

            <div className="mt-6 text-center">
              <h1 className="font-serif text-[clamp(2rem,5.5vw,2.5rem)] font-medium italic leading-[1.1] text-text-primary">
                {mode === "signin" ? "Welcome back" : "Create your account"}
              </h1>
              <p className="mt-2 font-sans text-[15px] text-text-secondary">
                {mode === "signin"
                  ? "Sign in to continue to your Axiom workspace."
                  : "Set up your Axiom account and start building your workspace."}
              </p>
            </div>

            <div className="mt-6">
              {mode === "signin" ? (
                <SignInForm />
              ) : (
                <SignUpForm onSignIn={() => setMode("signin")} />
              )}
            </div>
          </div>
        </motion.div>
      </div>
    </main>
  );
}
