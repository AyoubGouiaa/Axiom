import type { Metadata } from "next";
import DashboardApp from "@/components/dashboard/dashboard-app";
import { requireUserSession } from "@/lib/auth/require-auth";
import { getProjects, type ProjectRead } from "@/lib/api/projects";

export const metadata: Metadata = {
  title: "Dashboard — AXIOM",
  description: "Create and manage your AXIOM projects.",
};

export default async function DashboardPage() {
  const { user, accessToken } = await requireUserSession();

  // Pre-fetch projects server-side so the sidebar is populated on first paint.
  let recentProjects: ProjectRead[] = [];
  try {
    recentProjects = await getProjects(accessToken);
  } catch {
    // Non-fatal — the sidebar simply shows no projects until the next load.
  }

  return (
    <DashboardApp fullName={user.full_name} recentProjects={recentProjects} />
  );
}

