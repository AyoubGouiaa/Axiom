"use client";

import { useCallback, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import ProjectShell from "@/components/layout/project-shell";
import Workspace from "./workspace";
import type { IdeaComposerHandle } from "./idea-composer";
import { getBrowserAccessToken } from "@/lib/supabase/browser";
import { createProject, type ProjectRead } from "@/lib/api/projects";
import { ApiError } from "@/lib/api/client";

type DashboardAppProps = {
  fullName: string;
  recentProjects: ProjectRead[];
};

function translateCreateError(error: unknown): string {
  if (error instanceof ApiError && error.status === 401) {
    return "Your session expired. Please sign in again.";
  }
  return "We couldn't create your project. Please try again.";
}

export default function DashboardApp({
  fullName,
  recentProjects,
}: DashboardAppProps) {
  const router = useRouter();
  const [idea, setIdea] = useState("");
  const [recent, setRecent] = useState(recentProjects);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const composerRef = useRef<IdeaComposerHandle>(null);

  const handleNewProject = useCallback(() => {
    setIdea("");
    setCreateError(null);
    composerRef.current?.focus();
  }, []);

  const handleSubmitIdea = useCallback(
    async (value: string) => {
      if (creating) return;
      setCreating(true);
      setCreateError(null);

      try {
        const accessToken = await getBrowserAccessToken();
        if (!accessToken) {
          throw new ApiError(401, "No active session");
        }

        const project = await createProject(value, accessToken);
        // Never navigate with an undefined/missing project id — if the
        // backend returned a project without an id, treat it as a failure
        // and stop the flow instead of pushing /projects/undefined.
        if (!project?.id) {
          throw new ApiError(500, "The created project has no identifier.");
        }
        setRecent((prev) => [project, ...prev]);
        router.push(`/projects/${project.id}`);
      } catch (error) {
        setCreateError(translateCreateError(error));
      } finally {
        setCreating(false);
      }
    },
    [creating, router]
  );

  return (
    <ProjectShell
      fullName={fullName}
      recentProjects={recent}
      onNewProject={handleNewProject}
    >
      <Workspace
        value={idea}
        onChange={setIdea}
        onSubmit={handleSubmitIdea}
        textareaRef={composerRef}
        submitting={creating}
        submitError={createError}
      />
    </ProjectShell>
  );
}
