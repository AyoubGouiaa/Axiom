"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import AxiomLogo from "@/components/logo/axiom-logo";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";
import {
  ChevronLeftIcon,
  ChevronRightIcon,
  FolderIcon,
  PlusIcon,
  SignOutIcon,
} from "./icons";

export type RecentProject = {
  id: string;
  title: string;
};

type SidebarProps = {
  fullName: string;
  recentProjects: RecentProject[];
  activeProjectId?: string | null;
  onNewProject: () => void;
  collapsed: boolean;
  onToggle: () => void;
};

function initials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export default function Sidebar({
  fullName,
  recentProjects,
  activeProjectId,
  onNewProject,
  collapsed,
  onToggle,
}: SidebarProps) {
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
    <>
      {/* Mobile top bar */}
      <header className="flex h-16 shrink-0 items-center justify-between border-b border-bg-muted/60 bg-bg-warm/40 px-5 lg:hidden">
        <Link
          href="/dashboard"
          aria-label="AXIOM — Dashboard"
          className="rounded-sm opacity-90 transition-opacity hover:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
        >
          <AxiomLogo size={26} variant="static" showWordmark />
        </Link>
        <button
          type="button"
          onClick={handleSignOut}
          disabled={signingOut}
          aria-label="Sign out"
          className="rounded-lg p-2 text-text-tertiary transition-colors duration-150 hover:bg-bg-soft/60 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-60"
        >
          <SignOutIcon className="h-5 w-5" />
        </button>
      </header>

      {/* Desktop sidebar */}
      <aside
        className={`hidden shrink-0 flex-col overflow-hidden border-r border-bg-muted/60 bg-bg-warm/40 transition-[width] duration-300 ease-out lg:flex ${
          collapsed ? "w-[76px]" : "w-72"
        }`}
      >
        {/* Brand + collapse toggle */}
        <div className="flex flex-col items-center gap-4 px-4 pb-6 pt-6">
          <Link
            href="/dashboard"
            aria-label="AXIOM — Dashboard"
            title="AXIOM"
            className="rounded-sm opacity-90 transition-opacity hover:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
          >
            <AxiomLogo
              size={collapsed ? 26 : 30}
              variant="static"
              showWordmark={!collapsed}
            />
          </Link>
          <button
            type="button"
            onClick={onToggle}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-bg-muted bg-bg-primary text-text-tertiary transition-colors duration-200 hover:border-accent/30 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
          >
            {collapsed ? (
              <ChevronRightIcon className="h-4 w-4" />
            ) : (
              <ChevronLeftIcon className="h-4 w-4" />
            )}
          </button>
        </div>

        {/* New Project */}
        <div className="flex w-full justify-center px-4">
          {collapsed ? (
            <button
              type="button"
              onClick={onNewProject}
              aria-label="New project"
              title="New project"
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-bg-muted bg-bg-primary text-text-primary transition-colors duration-200 hover:border-accent/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
            >
              <PlusIcon className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              onClick={onNewProject}
              className="flex w-full items-center justify-center gap-2.5 rounded-xl border border-bg-muted bg-bg-primary px-4 py-3 font-sans text-sm font-medium text-text-primary transition-colors duration-200 hover:border-accent/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary"
            >
              <PlusIcon className="h-4 w-4" />
              New Project
            </button>
          )}
        </div>

        {/* Recent projects */}
        <nav
          aria-label="Recent projects"
          className={`flex-1 overflow-y-auto ${
            collapsed ? "px-3 py-6" : "px-4 py-7"
          }`}
        >
          {!collapsed && (
            <p className="mb-3 px-1 font-sans text-[11px] font-medium uppercase tracking-[0.25em] text-text-tertiary">
              Recent
            </p>
          )}
          {recentProjects.length > 0 ? (
            <ul
              className={
                collapsed
                  ? "flex flex-col items-center gap-1"
                  : "space-y-1"
              }
            >
              {recentProjects.map((project) => {
                const isActive = project.id === activeProjectId;
                return collapsed ? (
                  <li key={project.id}>
                    <Link
                      href={`/projects/${project.id}`}
                      title={project.title}
                      aria-current={isActive ? "page" : undefined}
                      className={`flex h-9 w-9 items-center justify-center rounded-lg transition-colors duration-150 ${
                        isActive
                          ? "bg-bg-soft/70 text-text-primary"
                          : "text-text-secondary hover:bg-bg-soft/60 hover:text-text-primary"
                      }`}
                    >
                      <FolderIcon className="h-[18px] w-[18px]" />
                    </Link>
                  </li>
                ) : (
                  <li key={project.id}>
                    <Link
                      href={`/projects/${project.id}`}
                      aria-current={isActive ? "page" : undefined}
                      className={`block truncate rounded-lg px-3 py-2 font-sans text-sm transition-colors duration-150 ${
                        isActive
                          ? "bg-bg-soft/70 font-medium text-text-primary"
                          : "text-text-secondary hover:bg-bg-soft/60 hover:text-text-primary"
                      }`}
                    >
                      {project.title}
                    </Link>
                  </li>
                );
              })}
            </ul>
          ) : collapsed ? null : (
            <p className="px-3 font-sans text-[13px] leading-relaxed text-text-tertiary/70">
              No projects yet. Start your first one below.
            </p>
          )}
        </nav>

        {/* User */}
        <div
          className={`flex items-center gap-3 border-t border-bg-muted/60 ${
            collapsed ? "flex-col py-4" : "justify-between px-5 py-4"
          }`}
        >
          {collapsed ? (
            <>
              <span
                aria-hidden="true"
                title={fullName}
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-bg-muted bg-bg-soft font-sans text-xs font-medium text-text-secondary"
              >
                {initials(fullName)}
              </span>
              <button
                type="button"
                onClick={handleSignOut}
                disabled={signingOut}
                aria-label="Sign out"
                title="Sign out"
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-text-tertiary transition-colors duration-150 hover:bg-bg-soft/60 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-60"
              >
                <SignOutIcon className="h-[18px] w-[18px]" />
              </button>
            </>
          ) : (
            <>
              <span className="min-w-0 truncate font-sans text-sm text-text-secondary">
                {fullName}
              </span>
              <button
                type="button"
                onClick={handleSignOut}
                disabled={signingOut}
                aria-label="Sign out"
                title="Sign out"
                className="shrink-0 rounded-lg p-2 text-text-tertiary transition-colors duration-150 hover:bg-bg-soft/60 hover:text-text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent disabled:opacity-60"
              >
                <SignOutIcon className="h-[18px] w-[18px]" />
              </button>
            </>
          )}
        </div>
      </aside>
    </>
  );
}
