/**
 * TypeScript types for the AXIOM workflow execution stream (Phase 2).
 * Mirrors the backend `StreamEvent` schema.
 */

export type StreamEvent = {
  type: string;
  project_id: string;
  workflow_run_id: string;
  timestamp: string;
  message: string;
  node: string | null;
  agent: string | null;
  tool: string | null;
  edge: string | null;
  category: string | null;
  data: Record<string, unknown> | null;
};

export type NodeStatus = "idle" | "queued" | "active" | "completed" | "failed";

/**
 * Icon variants the node cards can render for a curated activity.
 * Derived on the frontend from the backend's canonical `category` slug.
 */
export type ActivityIcon =
  | "search"
  | "thinking"
  | "analyze"
  | "plan"
  | "design"
  | "check"
  | "fail";

/** Deterministic frontend icon selection from a backend activity category. */
export const ACTIVITY_CATEGORY_ICON: Record<string, ActivityIcon> = {
  understanding: "thinking",
  identifying: "thinking",
  searching: "search",
  reviewing: "analyze",
  comparing: "analyze",
  connecting: "analyze",
  synthesizing: "analyze",
  narrowing: "analyze",
  exploring: "search",
  defining: "design",
  structuring: "design",
  refining: "design",
  preparing: "design",
  finalizing: "thinking",
  working: "analyze",
  completed: "check",
  failed: "fail",
};

export const WORKFLOW_NODES = [
  "knowledge_node",
  "dataset_node",
  "architecture_node",
  "roadmap_node",
  "system_design_node",
] as const;

export type WorkflowNode = (typeof WORKFLOW_NODES)[number];

export const AGENT_LABEL_MAP: Record<string, string> = {
  knowledge_node: "Knowledge Agent",
  dataset_node: "Dataset Agent",
  architecture_node: "Architecture Agent",
  roadmap_node: "Roadmap Agent",
  system_design_node: "System Design Agent",
};

export const WORKFLOW_EDGES = [
  { source: "knowledge_node", target: "architecture_node" },
  { source: "dataset_node", target: "architecture_node" },
  { source: "architecture_node", target: "roadmap_node" },
  { source: "roadmap_node", target: "system_design_node" },
] as const;

export function isRunningRejection(event: StreamEvent): boolean {
  return (
    event.type === "graph.failed" &&
    event.message ===
      "Workflow is already running on another connection. This stream will not duplicate execution."
  );
}
