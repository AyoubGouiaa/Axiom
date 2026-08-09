"use client";

import { useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import AxiomLogo from "@/components/logo/axiom-logo";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";

type AppShellUser = {
  full_name: string;
};

type AppShellProps = {
  user: AppShellUser;
  children: ReactNode;
};

export default function AppShell({ user, children }: AppShellProps) {
  const router = useRouter();
  const [signingOut, setSigningOut] = useState(false);

  async function handleSignOut() {
    if (signingOut) return;
    setSigningOut(true);
    try {
      await getSupabaseBrowserClient().auth.signOut();
    } catch {
      // Best-effort — cookies are cleared regardless.
    }
    router.push("/");
    router.refresh();
  }

  return (
    <div className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="sticky top-0 z-20 border-b border-bg-muted/60 bg-bg-primary/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 w-full max-w-[1200px] items-center justify-between px-6 md:px-8">
          {/* Logo */}
          <Link
            href="/dashboard"
            className="flex items-center gap-3 opacity-90 transition-opacity hover:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary rounded-sm"
            aria-label="AXIOM — Go to Dashboard"
          >
            <AxiomLogo size={28} variant="static" />
            <span className="font-sans text-sm font-medium uppercase tracking-[0.35em] text-text-primary">
              AXIOM
            </span>
          </Link>

          {/* User info + sign-out */}
          <nav aria-label="App navigation" className="flex items-center gap-5">
            <span className="hidden font-sans text-sm text-text-secondary sm:inline">
              {user.full_name}
            </span>
            <button
              type="button"
              onClick={handleSignOut}
              disabled={signingOut}
              aria-label="Sign out"
              className="font-sans text-sm text-text-tertiary transition-colors duration-200 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary rounded-sm disabled:opacity-60"
            >
              {signingOut ? "Signing out…" : "Sign out"}
            </button>
          </nav>
        </div>
      </header>

      {/* Page content */}
      <main className="flex-1">{children}</main>
    </div>
  );
}
