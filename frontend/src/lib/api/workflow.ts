import { apiGet, apiPost } from "./client";
import type { WorkflowRunRead, ArtifactRead } from "./types";

/**
 * Start the AI workflow for a project.
 *
 * The backend executes the full LangGraph pipeline synchronously and persists
 * the five artifacts. This call blocks until the workflow completes or fails.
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
