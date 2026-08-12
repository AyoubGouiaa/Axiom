"use client";

import { useCallback, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import Sidebar, { type RecentProject } from "@/components/dashboard/sidebar";

const COLLAPSED_STORAGE_KEY = "axiom:sidebar-collapsed";

type ProjectShellProps = {
  fullName: string;
  recentProjects: RecentProject[];
  activeProjectId?: string | null;
  onNewProject?: () => void;
  children: ReactNode;
};

/**
 * Shared application frame for the dashboard and project pages.
 *
 * Renders the persistent AXIOM sidebar next to the page content so navigating
 * between the dashboard and a project workspace feels like one continuous
 * application. The sidebar collapse preference is remembered across pages.
 */
export default function ProjectShell({
  fullName,
  recentProjects,
  activeProjectId,
  onNewProject,
  children,
}: ProjectShellProps) {
  const router = useRouter();
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem(COLLAPSED_STORAGE_KEY) === "1";
  });

  const handleToggle = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem(COLLAPSED_STORAGE_KEY, next ? "1" : "0");
      return next;
    });
  }, []);

  const handleNewProject = useCallback(() => {
    if (onNewProject) {
      onNewProject();
      return;
    }
    router.push("/dashboard");
  }, [onNewProject, router]);

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-bg-primary lg:flex-row">
      <Sidebar
        fullName={fullName}
        recentProjects={recentProjects}
        activeProjectId={activeProjectId}
        onNewProject={handleNewProject}
        collapsed={collapsed}
        onToggle={handleToggle}
      />
      <main className="flex min-w-0 flex-1 flex-col overflow-y-auto">{children}</main>
    </div>
  );
}
