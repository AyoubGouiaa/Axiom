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

export default async function ProjectPage({ params }: Props) {
  const { user, accessToken } = await requireUserSession();
  const { id } = await params;

  console.log("[ProjectPage] id param:", id);
  console.log("[ProjectPage] token prefix:", accessToken?.substring(0, 20));
  console.log("[ProjectPage] user.id:", user.id);

  let recentProjects: ProjectRead[] = [];
  let project: ProjectRead | null = null;
  try {
    [recentProjects, project] = await Promise.all([
      getProjects(accessToken),
      getProject(id, accessToken),
    ]);
    console.log("[ProjectPage] getProject succeeded, project.id:", project?.id, "user_id:", project?.user_id);
    console.log("[ProjectPage] recentProjects count:", recentProjects.length);
    console.log("[ProjectPage] recentProjects ids:", recentProjects.map((p) => p.id).join(","));
  } catch (error) {
    console.log("[ProjectPage] CATCH error:", error);
    console.log("[ProjectPage] error instanceof ApiError:", error instanceof ApiError);
    if (error instanceof ApiError) {
      console.log("[ProjectPage] error.status:", error.status, "error.message:", error.message);
    }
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
      <ProjectWorkspace projectId={project.id} idea={project.idea} />
    </ProjectShell>
  );
}
