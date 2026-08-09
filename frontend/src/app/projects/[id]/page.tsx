import type { Metadata } from "next";
import Link from "next/link";
import AppShell from "@/components/layout/app-shell";
import { requireUser } from "@/lib/auth/require-auth";

type Props = {
  params: Promise<{ id: string }>;
};

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  return {
    title: `Project ${id} — AXIOM`,
    description: `View the AI-generated engineering plan for project ${id}.`,
  };
}

export default async function ProjectPage({ params }: Props) {
  const user = await requireUser();
  const { id } = await params;

  return (
    <AppShell user={user}>
      <div className="mx-auto w-full max-w-[1200px] px-6 py-16 md:px-8 md:py-20">
        {/* Breadcrumb */}
        <div className="mb-10">
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 font-sans text-sm text-text-tertiary transition-colors duration-200 hover:text-text-primary"
          >
            <span aria-hidden="true">←</span>
            All projects
          </Link>
        </div>

        {/* Page header */}
        <div className="mb-12">
          <p className="mb-2 font-sans text-xs uppercase tracking-[0.25em] text-text-tertiary">
            Project
          </p>
          <h1 className="font-serif italic font-medium text-[clamp(2rem,5vw,3.25rem)] leading-[1.1] text-text-primary">
            {id}
          </h1>
          <p className="mt-3 font-sans text-[15px] text-text-secondary">
            AI-generated engineering plan — pipeline results will appear here.
          </p>
        </div>

        {/* Phase cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {PHASES.map((phase) => (
            <div
              key={phase.key}
              className="flex flex-col gap-4 rounded-2xl border border-bg-muted bg-bg-warm/60 px-6 py-6"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-bg-muted bg-bg-soft text-text-tertiary">
                {phase.icon}
              </div>
              <div>
                <h2 className="font-sans text-sm font-medium text-text-primary">
                  {phase.label}
                </h2>
                <p className="mt-1 font-sans text-xs leading-relaxed text-text-tertiary">
                  {phase.description}
                </p>
              </div>
              <div className="mt-auto">
                <span className="inline-flex items-center rounded-full border border-bg-muted bg-bg-primary px-3 py-1 font-sans text-[11px] text-text-tertiary/70">
                  Pending
                </span>
              </div>
            </div>
          ))}
        </div>

        {/* Coming soon note */}
        <div className="mt-12 flex items-center gap-4">
          <span className="h-px flex-1 bg-bg-muted/60" />
          <span className="font-sans text-xs text-text-tertiary/60">
            Live pipeline streaming — coming in a future phase
          </span>
          <span className="h-px flex-1 bg-bg-muted/60" />
        </div>
      </div>
    </AppShell>
  );
}

/* ─── Phase definitions ─────────────────────────────────────── */

const PHASES = [
  {
    key: "knowledge",
    label: "Knowledge",
    description: "Research existing solutions, libraries, and prior art.",
    icon: <SearchIcon />,
  },
  {
    key: "dataset",
    label: "Dataset",
    description: "Curate relevant data sources and training references.",
    icon: <DatabaseIcon />,
  },
  {
    key: "roadmap",
    label: "Roadmap",
    description: "Generate a phased implementation timeline.",
    icon: <MapIcon />,
  },
  {
    key: "system-design",
    label: "System Design",
    description: "Produce architecture diagrams and component contracts.",
    icon: <LayersIcon />,
  },
];

/* ─── Icons ─────────────────────────────────────────────────── */

function SearchIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </svg>
  );
}

function DatabaseIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      <ellipse cx="12" cy="5" rx="9" ry="3" />
      <path d="M3 5v14c0 1.657 4.03 3 9 3s9-1.343 9-3V5" />
      <path d="M3 12c0 1.657 4.03 3 9 3s9-1.343 9-3" />
    </svg>
  );
}

function MapIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      <path d="M9 20l-5.447-2.724A1 1 0 0 1 3 16.382V5.618a1 1 0 0 1 1.447-.894L9 7m0 13 6-3m-6 3V7m6 10 4.553 2.276A1 1 0 0 0 21 18.382V7.618a1 1 0 0 0-.553-.894L15 4m0 13V4M9 7l6-3" />
    </svg>
  );
}

function LayersIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      <path d="m12 2 10 6.5-10 6.5L2 8.5 12 2Z" />
      <path d="m2 15 10 6.5 10-6.5" />
      <path d="m2 11.5 10 6.5 10-6.5" />
    </svg>
  );
}
