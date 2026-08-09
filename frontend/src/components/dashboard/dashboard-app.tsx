"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Sidebar, { type RecentProject } from "./sidebar";
import Workspace from "./workspace";
import type { IdeaComposerHandle } from "./idea-composer";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";
import { createProject, getProjects } from "@/lib/api/projects";

type DashboardAppProps = {
  fullName: string;
  initialProjects: RecentProject[];
};

export default function DashboardApp({
  fullName,
  initialProjects,
}: DashboardAppProps) {
  const [idea, setIdea] = useState("");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [projects, setProjects] = useState<RecentProject[]>(initialProjects);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const composerRef = useRef<IdeaComposerHandle>(null);

  // Load projects on mount so the list is always up-to-date with the server.
  // `initialProjects` (from the server component) provides the first paint;
  // this effect refreshes after client hydration.
  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const supabase = getSupabaseBrowserClient();
        const {
          data: { session },
        } = await supabase.auth.getSession();
        if (!session?.access_token || cancelled) return;
        const fetched = await getProjects(session.access_token);
        if (!cancelled) {
          setProjects(fetched.map((p) => ({ id: p.id, title: p.title })));
        }
      } catch {
        // Silently ignore — initialProjects is still shown.
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const handleNewProject = useCallback(() => {
    setIdea("");
    setSubmitError(null);
    composerRef.current?.focus();
  }, []);

  const handleToggleSidebar = useCallback(() => {
    setSidebarCollapsed((collapsed) => !collapsed);
  }, []);

  const handleSubmit = useCallback(
    async (text: string) => {
      if (submitting) return;
      setSubmitting(true);
      setSubmitError(null);

      try {
        const supabase = getSupabaseBrowserClient();
        const {
          data: { session },
        } = await supabase.auth.getSession();

        if (!session?.access_token) {
          setSubmitError("Session expired. Please sign in again.");
          return;
        }

        const created = await createProject(text, session.access_token);
        // Prepend to state — the new project is always first.
        setProjects((prev) => [
          { id: created.id, title: created.title },
          ...prev,
        ]);
        setIdea("");
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to create project.";
        setSubmitError(message);
      } finally {
        setSubmitting(false);
      }
    },
    [submitting]
  );

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-bg-primary lg:flex-row">
      <Sidebar
        fullName={fullName}
        recentProjects={projects}
        onNewProject={handleNewProject}
        collapsed={sidebarCollapsed}
        onToggle={handleToggleSidebar}
      />
      <main className="flex min-w-0 flex-1 flex-col overflow-y-auto">
        <Workspace
          value={idea}
          onChange={setIdea}
          onSubmit={handleSubmit}
          textareaRef={composerRef}
          submitting={submitting}
          submitError={submitError}
        />
      </main>
    </div>
  );
}

