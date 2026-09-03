"use client";

import { useCallback, useState } from "react";
import { getSupabaseBrowserClient } from "@/lib/supabase/browser";
import { startWorkflow, getArtifacts } from "@/lib/api/workflow";
import type { ArtifactRead } from "@/lib/api/types";
import { ApiError } from "@/lib/api/client";
import ArtifactRenderer from "@/components/artifacts/artifact-renderer";

type WorkflowStatus = "idle" | "waiting" | "done" | "error";

type ProjectWorkspaceProps = {
  projectId: string;
  idea: string;
};

function translateWorkflowError(error: unknown): string {
  if (error instanceof ApiError && error.status === 401) {
    return "Your session expired. Please sign in again.";
  }
  if (error instanceof ApiError) {
    return error.message || "The workflow could not be started.";
  }
  return "Something went wrong. Please try again.";
}

export default function ProjectWorkspace({
  projectId,
  idea,
}: ProjectWorkspaceProps) {
  const [status, setStatus] = useState<WorkflowStatus>("idle");
  const [artifacts, setArtifacts] = useState<ArtifactRead[] | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleGenerate = useCallback(async () => {
    if (status === "waiting") return;

    setStatus("waiting");
    setErrorMessage(null);
    setArtifacts(null);

    try {
      const {
        data: { session },
      } = await getSupabaseBrowserClient().auth.getSession();
      if (!session?.access_token) {
        throw new ApiError(401, "No active session");
      }

      const run = await startWorkflow(projectId, session.access_token);
      const arts = await getArtifacts(
        projectId,
        run.id,
        session.access_token
      );
      setArtifacts(arts);
      setStatus("done");
    } catch (error) {
      setErrorMessage(translateWorkflowError(error));
      setStatus("error");
    }
  }, [projectId, status]);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-8 sm:px-6">
          <p className="mb-5 text-center font-sans text-[11px] uppercase tracking-[0.2em] text-text-tertiary/70">
            Project history
          </p>

          {/* User message — idea */}
          <div className="flex justify-end">
            <div className="max-w-[80%] sm:max-w-[70%]">
              <p className="mb-1.5 text-right font-sans text-xs uppercase tracking-[0.2em] text-text-tertiary/70">
                You
              </p>
              <div className="rounded-2xl rounded-br-sm bg-accent px-5 py-3.5 text-[15px] leading-relaxed text-bg-primary shadow-warm">
                {idea}
              </div>
            </div>
          </div>

          {/* Waiting state */}
          {status === "waiting" && (
            <div className="mt-10 flex justify-start">
              <div className="max-w-[85%]">
                <p className="mb-1.5 font-sans text-xs uppercase tracking-[0.2em] text-text-tertiary/70">
                  AXIOM
                </p>
                <div className="rounded-2xl rounded-bl-sm border border-bg-muted bg-bg-warm/70 px-5 py-4">
                  <div className="flex items-center gap-3">
                    <div className="flex gap-1">
                      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40" />
                      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40 [animation-delay:150ms]" />
                      <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40 [animation-delay:300ms]" />
                    </div>
                    <span className="font-sans text-[14px] text-text-tertiary">
                      Generating your project plan…
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Error state */}
          {status === "error" && errorMessage && (
            <div className="mt-10 flex justify-start">
              <div className="max-w-[85%]">
                <p className="mb-1.5 font-sans text-xs uppercase tracking-[0.2em] text-text-tertiary/70">
                  AXIOM
                </p>
                <div className="rounded-2xl rounded-bl-sm border border-error/20 bg-error-soft/30 px-5 py-4">
                  <p className="font-sans text-[14px] text-error">
                    {errorMessage}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Completed artifacts */}
          {status === "done" && artifacts && artifacts.length > 0 && (
            <div className="mt-10 flex justify-start">
              <div className="w-full max-w-[95%]">
                <p className="mb-1.5 font-sans text-xs uppercase tracking-[0.2em] text-text-tertiary/70">
                  AXIOM
                </p>
                <div className="rounded-2xl rounded-bl-sm border border-bg-muted bg-bg-warm/40 px-5 py-6 sm:px-8">
                  <ArtifactRenderer artifacts={artifacts} />
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Bottom action area */}
      <div className="mx-auto w-full max-w-3xl shrink-0 px-4 pb-5 sm:px-6">
        {(status === "idle" || status === "error") && (
          <button
            type="button"
            onClick={handleGenerate}
            className="w-full rounded-2xl border border-bg-muted bg-accent px-5 py-3.5 font-sans text-[15px] font-medium text-bg-primary shadow-warm transition-colors duration-200 hover:bg-accent-hover focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-accent/10"
          >
            {status === "error" ? "Retry" : "Generate Project Plan"}
          </button>
        )}
        {status === "waiting" && (
          <div className="flex items-center justify-center gap-2 py-3.5">
            <svg
              aria-hidden="true"
              className="h-4 w-4 animate-spin text-text-tertiary"
              viewBox="0 0 24 24"
              fill="none"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="3"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
            <span className="font-sans text-[13px] text-text-tertiary">
              Working…
            </span>
          </div>
        )}
        {status === "done" && (
          <button
            type="button"
            onClick={handleGenerate}
            className="w-full rounded-2xl border border-bg-muted bg-bg-warm/70 px-5 py-3.5 font-sans text-[15px] font-medium text-text-primary transition-colors duration-200 hover:bg-bg-soft focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-accent/10"
          >
            Regenerate Plan
          </button>
        )}
      </div>
    </div>
  );
}
