import type { Metadata } from "next";
import DashboardApp from "@/components/dashboard/dashboard-app";
import { requireUser } from "@/lib/auth/require-auth";
import { getServerSupabaseClient } from "@/lib/supabase/server";
import { getProjects } from "@/lib/api/projects";

export const metadata: Metadata = {
  title: "Dashboard — AXIOM",
  description: "Create and manage your AXIOM projects.",
};

export default async function DashboardPage() {
  const user = await requireUser();

  // Pre-fetch projects server-side so the sidebar is populated on first paint.
  let initialProjects: { id: string; title: string }[] = [];
  try {
    const supabase = await getServerSupabaseClient();
    const {
      data: { session },
    } = await supabase.auth.getSession();
    if (session?.access_token) {
      const projects = await getProjects(session.access_token);
      initialProjects = projects.map((p) => ({ id: p.id, title: p.title }));
    }
  } catch {
    // Non-fatal — the client-side effect will retry.
  }

  return (
    <DashboardApp fullName={user.full_name} initialProjects={initialProjects} />
  );
}

