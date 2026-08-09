import type { Metadata } from "next";
import AppShell from "@/components/layout/app-shell";
import Button from "@/components/ui/button";
import { requireUser } from "@/lib/auth/require-auth";

export const metadata: Metadata = {
  title: "Dashboard — AXIOM",
  description: "View and manage your AXIOM projects.",
};

export default async function DashboardPage() {
  const user = await requireUser();

  return (
    <AppShell user={user}>
      <div className="mx-auto w-full max-w-[1200px] px-6 py-16 md:px-8 md:py-20">
        {/* Page header */}
        <div className="mb-12">
          <h1 className="font-serif italic font-medium text-[clamp(2rem,5vw,3.25rem)] leading-[1.1] text-text-primary">
            Your Projects
          </h1>
          <p className="mt-3 font-sans text-[15px] text-text-secondary">
            All your AI-powered engineering plans in one place.
          </p>
        </div>

        {/* Empty state */}
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-bg-muted bg-bg-warm/50 px-8 py-20 text-center">
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-full border border-bg-muted bg-bg-soft text-text-tertiary">
            <FolderIcon />
          </div>
          <h2 className="font-serif italic font-medium text-2xl text-text-primary">
            No projects yet
          </h2>
          <p className="mt-2 max-w-xs font-sans text-sm leading-relaxed text-text-secondary">
            Start by describing your project idea. AXIOM will turn it into a
            complete engineering plan.
          </p>
          <div className="mt-8">
            <Button href="/projects/new" variant="primary" size="md" withArrow>
              New Project
            </Button>
          </div>
        </div>

        {/* Phase preview — coming soon strip */}
        <div className="mt-16 flex flex-wrap items-center gap-3">
          {PHASES.map((phase, i) => (
            <div
              key={phase}
              className="flex items-center gap-3 text-text-tertiary"
            >
              <span className="font-sans text-sm">{phase}</span>
              {i < PHASES.length - 1 && (
                <span aria-hidden="true" className="h-px w-5 bg-bg-muted" />
              )}
            </div>
          ))}
          <span className="ml-auto font-sans text-xs text-text-tertiary/60">
            AI pipeline — coming soon
          </span>
        </div>
      </div>
    </AppShell>
  );
}

const PHASES = ["Knowledge", "Dataset", "Roadmap", "System Design"];

function FolderIcon() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-5 w-5"
    >
      <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z" />
    </svg>
  );
}
