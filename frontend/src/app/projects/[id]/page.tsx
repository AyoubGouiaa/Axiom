import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";
import ProjectShell from "@/components/layout/project-shell";
import ProjectWorkspace from "@/components/project/project-workspace";
import { requireUserSession } from "@/lib/auth/require-auth";
import { getProject, getProjects, type ProjectRead } from "@/lib/api/projects";
import { ApiError } from "@/lib/api/client";

type Props = {
  params: Promise<{ id: string }>;
};

export const metadata: Metadata = {
  title: "Project — AXIOM",
  description: "Your AXIOM project workspace.",
};

// A project id is a UUID as produced by the backend. Rejecting anything else
// (empty string, "undefined", garbage) up front guarantees the workspace is
// only ever mounted with a real project id — so the client can never emit a
// workflow-start request like POST /projects//workflow-runs.
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export default async function ProjectPage({ params }: Props) {
  const { user, accessToken } = await requireUserSession();
  const { id } = await params;

  if (!UUID_RE.test(id)) {
    notFound();
  }

  let recentProjects: ProjectRead[] = [];
  let project: ProjectRead | null = null;
  try {
    [recentProjects, project] = await Promise.all([
      getProjects(accessToken),
      getProject(id, accessToken),
    ]);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    if (error instanceof ApiError && error.status === 401) {
      redirect("/auth");
    }
    redirect("/dashboard");
  }

  if (!project) {
    redirect("/dashboard");
  }

  return (
    <ProjectShell
      fullName={user.full_name}
      recentProjects={recentProjects}
      activeProjectId={project.id}
    >
      <ProjectWorkspace key={project.id} projectId={project.id} idea={project.idea} />
    </ProjectShell>
  );
}
