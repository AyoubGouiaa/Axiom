"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { getBrowserAccessToken } from "@/lib/supabase/browser";
import {
  startWorkflow,
  cancelWorkflow,
  getArtifacts,
  getWorkflowRuns,
} from "@/lib/api/workflow";
import { createProject } from "@/lib/api/projects";
import type { ArtifactRead, WorkflowRunStatus } from "@/lib/api/types";
import { ApiError } from "@/lib/api/client";
import RevealArtifactRenderer from "@/components/artifacts/reveal-artifact-renderer";
import IdeaComposer from "@/components/dashboard/idea-composer";
import { useWorkflowStream } from "@/lib/api/use-workflow-stream";
import ExecutionGraph from "./execution-graph";
import { motion, AnimatePresence } from "motion/react";

type WorkflowStatus =
  | "idle"
  | "loading"
  | "executing"
  | "polling"
  | "transitioning"
  | "done"
  | "error"
  | "cancelled"
  | "cancelling";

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
  const router = useRouter();
  const [status, setStatus] = useState<WorkflowStatus>("loading");
  const [artifacts, setArtifacts] = useState<ArtifactRead[] | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  
  const [activeRunId, setActiveRunId] = useState<string | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  
  const hasStartedRef = useRef(false);

  // Project-composer state (dashboards composer reused at the bottom of the
  // workspace). Submitting creates a new project from the message.
  const [composerValue, setComposerValue] = useState("");
  const [creatingNew, setCreatingNew] = useState(false);
  const [composerError, setComposerError] = useState<string | null>(null);

  // Hook handles the SSE connection. We conditionally start it when status is executing.
  const shouldStream = status === "executing" || status === "transitioning";
  const streamState = useWorkflowStream(
    projectId,
    shouldStream ? activeRunId : null,
    shouldStream ? accessToken : null
  );

  // A workflow is considered running from the moment it starts until the SSE
  // stream has completed (or been replaced by polling) — this drives the
  // composer send/Stop button.
  const isRunning =
    status === "executing" ||
    status === "polling" ||
    status === "transitioning" ||
    status === "cancelling";
  const isStopping = status === "cancelling";

  const handleCancel = useCallback(async () => {
    if (!activeRunId) return;
    setStatus("cancelling");
    try {
      const accessToken = await getBrowserAccessToken();
      if (accessToken) {
        await cancelWorkflow(projectId, activeRunId, accessToken);
      }
    } catch (error) {
      console.error("Cancel workflow error", error);
    }

    setStatus("cancelled");
    setErrorMessage(
      "Workflow cancelled. The interrupted run is abandoned — start a new generation anytime."
    );
  }, [projectId, activeRunId]);

  const handleComposerSubmit = useCallback(
    async (value: string) => {
      if (creatingNew || isRunning) return;
      setCreatingNew(true);
      setComposerError(null);

      try {
        const accessToken = await getBrowserAccessToken();
        if (!accessToken) {
          throw new ApiError(401, "No active session");
        }

        const project = await createProject(value, accessToken);
        // Never navigate with an undefined/missing project id — stop here and
        // surface the error instead of routing to /projects/undefined.
        if (!project?.id) {
          throw new ApiError(500, "The created project has no identifier.");
        }
        setComposerValue("");
        router.push(`/projects/${project.id}`);
      } catch (error) {
        setComposerError(translateWorkflowError(error));
        setCreatingNew(false);
      }
    },
    [creatingNew, isRunning, router]
  );

  // Initial Hydration
  useEffect(() => {
    let cancelled = false;

    async function hydrate() {
      // A workspace can never run without a real project id — the page layer
      // validates it, but guard here too so a missing id can never trigger a
      // workflow-start request (POST /projects//workflow-runs).
      if (!projectId) {
        if (!cancelled) setStatus("idle");
        return;
      }

      try {
        const accessToken = await getBrowserAccessToken();
        if (!accessToken) {
          if (!cancelled) setStatus("idle");
          return;
        }
        if (!cancelled) setAccessToken(accessToken);

        const runs = await getWorkflowRuns(projectId, accessToken);
        const completed = runs.find(
          (run) => run.status === ("COMPLETED" as WorkflowRunStatus)
        );

        if (completed) {
          const arts = await getArtifacts(
            projectId,
            completed.id,
            accessToken
          );
          if (cancelled) return;
          if (arts.length > 0) {
            setArtifacts(arts);
            setStatus("done");
          } else {
            setStatus("idle");
          }
          return;
        }

        const pending = runs.find((run) => run.status === ("PENDING" as WorkflowRunStatus));
        if (pending) {
          if (cancelled) return;
          setActiveRunId(pending.id);
          setStatus("executing");
          return;
        }
        
        const running = runs.find((run) => run.status === ("RUNNING" as WorkflowRunStatus));
        if (running) {
          if (cancelled) return;
          setActiveRunId(running.id);
          setStatus("executing"); // It might get rejected -> polling, but we try connecting first
          return;
        }

        const failed = runs.find((run) => run.status === ("FAILED" as WorkflowRunStatus));
        if (failed && runs.length === 1) {
          if (cancelled) return;
          setErrorMessage(failed.error_message || "Workflow failed");
          setStatus("error");
          return;
        }

        // A cancelled run is abandoned — do NOT resume it and do NOT
        // auto-start a new generation. The user must explicitly start one.
        const cancelledRun = runs.find(
          (run) => run.status === ("CANCELLED" as WorkflowRunStatus)
        );
        if (cancelledRun) {
          if (cancelled) return;
          setErrorMessage(
            "Your last generation was cancelled. Start a new one when you are ready."
          );
          setStatus("cancelled");
          return;
        }

        if (cancelled) return;
        if (hasStartedRef.current) return;
        hasStartedRef.current = true;
        
        // Auto-start new project
        try {
          const run = await startWorkflow(projectId, accessToken);
          if (cancelled) return;
          setActiveRunId(run.id);
          setStatus("executing");
        } catch (error) {
          if (cancelled) return;
          setErrorMessage(translateWorkflowError(error));
          setStatus("error");
        }
      } catch {
        if (!cancelled) setStatus("idle");
      }
    }

    hydrate();
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  // Stream State Reactions
  useEffect(() => {
    if (!streamState) return;

    queueMicrotask(() => {
      if (streamState.streamStatus === "rejected" && status === "executing") {
        setStatus("polling");
      } else if (streamState.streamStatus === "completed" && status === "executing") {
        setStatus("transitioning");
        
        // Wait 1.5s then fetch artifacts
        setTimeout(async () => {
          try {
            if (!activeRunId || !accessToken) return;
            const arts = await getArtifacts(projectId, activeRunId, accessToken);
            setArtifacts(arts);
            setStatus("done");
            // Single-shot refresh at this natural completion boundary so the
            // server re-renders and the sidebar picks up the LLM-generated
            // project title the backend patches in the background. Not a loop —
            // the status already left "executing" and never re-enters it.
            router.refresh();
          } catch (error) {
            setErrorMessage(translateWorkflowError(error));
            setStatus("error");
          }
        }, 1500);
        
      } else if (streamState.streamStatus === "failed" && status === "executing") {
        setErrorMessage("Workflow execution failed");
        setStatus("error");
      } else if (streamState.streamStatus === "cancelled" && status === "executing") {
        setStatus("cancelled");
        setErrorMessage("Workflow cancelled. You can start a new generation anytime.");
      }
    });
  }, [streamState, status, projectId, activeRunId, accessToken, router]);

  // Polling Fallback
  useEffect(() => {
    if (status !== "polling" || !accessToken) return;
    
    let active = true;
    const interval = setInterval(async () => {
      try {
        const runs = await getWorkflowRuns(projectId, accessToken);
        // We look at the most recent run
        const run = runs[0];
        if (!run) return;
        
        if (run.status === "COMPLETED") {
          const arts = await getArtifacts(projectId, run.id, accessToken);
          if (active) {
            setArtifacts(arts);
            setStatus("done");
            // Same single-shot sidebar title sync as the SSE path.
            router.refresh();
          }
        } else if (run.status === "FAILED") {
          if (active) {
            setErrorMessage(run.error_message || "Workflow failed");
            setStatus("error");
          }
        }
      } catch (err) {
        console.error("Polling error", err);
      }
    }, 4000);
    
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [status, projectId, accessToken, router]);

  const showExecutionUI = status === "executing" || status === "polling" || status === "transitioning";
  const isPolling = status === "polling";
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full px-6 py-8 lg:px-12">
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

          {/* Error / Cancelled state */}
          {(status === "error" || status === "cancelled") && errorMessage && (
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

          {/* Execution UI (Graph + Feed) */}
          <AnimatePresence>
            {showExecutionUI && streamState && (
              <motion.div 
                className="mt-10 flex w-full flex-col gap-6"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.6 }}
              >
                <div className="flex items-center gap-3 self-start">
                  <div className="flex gap-1">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40" />
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40 [animation-delay:150ms]" />
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-text-tertiary/40 [animation-delay:300ms]" />
                  </div>
                  <span className="font-sans text-[14px] text-text-tertiary">
                    {isPolling 
                      ? "Your project is being generated on another session. Waiting for results…" 
                      : "Generating your project plan…"}
                  </span>
                </div>
                
                <ExecutionGraph nodeStates={streamState.nodeStates} isPolling={isPolling} activities={streamState.activities} />
              </motion.div>
            )}
          </AnimatePresence>

          {/* Completed artifacts — rendered flat on the page background,
              no surrounding card; sections carry the hierarchy instead. */}
          <AnimatePresence>
            {status === "done" && artifacts && artifacts.length > 0 && (
              <motion.div
                className="mt-12"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.6 }}
              >
                <p className="mb-6 font-sans text-[11px] uppercase tracking-[0.2em] text-text-tertiary/70">
                  AXIOM
                </p>
                <RevealArtifactRenderer artifacts={artifacts} />
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Bottom composer — the same idea composer as the dashboard, reused
          verbatim. It doubles as the Stop/Cancel controller while a workflow
          is running (real backend cancellation, duplicate-safe). */}
      <div className="mx-auto w-full shrink-0 px-6 pb-6 pt-3 lg:px-12">
        <div className="mx-auto w-full max-w-4xl">
          <IdeaComposer
            value={composerValue}
            onChange={setComposerValue}
            onSubmit={handleComposerSubmit}
            placeholder="Describe your next project…"
            disabled={creatingNew}
            running={isRunning}
            stopping={isStopping}
            onStop={handleCancel}
          />
          {composerError && (
            <p
              role="alert"
              className="mt-3 text-center font-sans text-[13px] text-error"
            >
              {composerError}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
