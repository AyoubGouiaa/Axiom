import { apiGet, apiPost } from "./client";
import type { WorkflowRunRead, ArtifactRead } from "./types";

/**
 * Start the AI workflow for a project.
 *
 * Returns a PENDING WorkflowRun immediately (non-blocking). The actual
 * execution happens over the SSE stream at `/stream`. Polling this run's
 * status via getWorkflowRuns is optional — the SSE hook drives the UI.
 */
export function startWorkflow(
  projectId: string,
  accessToken: string
): Promise<WorkflowRunRead> {
  return apiPost<Record<string, never>, WorkflowRunRead>(
    `/api/v1/projects/${encodeURIComponent(projectId)}/workflow-runs`,
    {},
    accessToken
  );
}

/**
 * Cancel a running workflow for a project.
 *
 * The backend sets the run to CANCELLED and cancels the asyncio task. The
 * resulting run is never treated as a valid result and is never resumed.
 */
export function cancelWorkflow(
  projectId: string,
  runId: string,
  accessToken: string
): Promise<{ status: string; run_id: string }> {
  return apiPost<Record<string, never>, { status: string; run_id: string }>(
    `/api/v1/projects/${encodeURIComponent(
      projectId
    )}/workflow-runs/${encodeURIComponent(runId)}/cancel`,
    {},
    accessToken
  );
}

/**
 * List workflow runs for a project, most recent first.
 */
export function getWorkflowRuns(
  projectId: string,
  accessToken: string
): Promise<WorkflowRunRead[]> {
  return apiGet<WorkflowRunRead[]>(
    `/api/v1/projects/${encodeURIComponent(projectId)}/workflow-runs`,
    accessToken
  );
}

/**
 * Retrieve the artifacts produced by a specific workflow run.
 */
export function getArtifacts(
  projectId: string,
  runId: string,
  accessToken: string
): Promise<ArtifactRead[]> {
  return apiGet<ArtifactRead[]>(
    `/api/v1/projects/${encodeURIComponent(projectId)}/workflow-runs/${encodeURIComponent(runId)}/artifacts`,
    accessToken
  );
}
