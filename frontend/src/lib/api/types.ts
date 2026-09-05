export type WorkflowRunStatus =
  | "PENDING"
  | "RUNNING"
  | "COMPLETED"
  | "FAILED"
  | "CANCELLED";

export type WorkflowRunRead = {
  id: string;
  project_id: string;
  status: WorkflowRunStatus;
  executed_agents: string[];
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type ArtifactType =
  | "RESEARCH_PAPERS"
  | "DATASETS"
  | "ARCHITECTURE"
  | "ROADMAP"
  | "DIAGRAM";

export type ArtifactRead = {
  id: string;
  project_id: string;
  workflow_run_id: string;
  artifact_type: ArtifactType;
  produced_by_agent: string;
  title: string;
  content: Record<string, unknown>;
  created_at: string;
  updated_at: string;
};

export type SourceType =
  | "journal"
  | "conference"
  | "preprint"
  | "book"
  | "documentation"
  | "website"
  | "other";

export type ResearchPaper = {
  title: string;
  authors: string[];
  publication_date: string | null;
  publisher: string | null;
  url: string;
  source_type: SourceType;
  summary: string;
  context: string | null;
  problem: string | null;
  findings: string[];
  relevance: string;
};

export type ResearchResult = {
  papers: ResearchPaper[];
};

export type DatasetEntry = {
  name: string;
  provider: string;
  url: string;
  description: string;
  use_case: string;
  domain: string;
  size: string | null;
  format: string | null;
  license: string | null;
  characteristics: string[];
  relevance: string;
  access_info: string | null;
};

export type DatasetResult = {
  datasets: DatasetEntry[];
};

export type ArchitectureComponent = {
  name: string;
  layer: string;
  responsibility: string;
  technologies: string[];
  communicates_with: string[];
};

export type ArchitectureDecision = {
  decision: string;
  rationale: string | null;
  tradeoffs: string[];
};

export type ArchitectureCandidate = {
  style: string;
  overview: string;
  components: ArchitectureComponent[];
  data_flow: string[];
  decisions: ArchitectureDecision[];
};

export type ArchitectureResult = {
  candidates: ArchitectureCandidate[];
  selected_architecture: ArchitectureCandidate;
  selection_reason: string;
};

export type Complexity = "low" | "medium" | "high";

export type RoadmapStep = {
  step_number: number;
  title: string;
  explanation: string;
  tasks: string[];
  reason: string;
  expected_result: string;
  completion_criteria: string;
};

export type RoadmapPhase = {
  phase_number: number;
  title: string;
  description: string;
  goal: string;
  reason: string;
  prerequisites: string[];
  steps: RoadmapStep[];
  completion_criteria: string;
};

export type RoadmapResult = {
  project_goal: string;
  overview: string;
  phases: RoadmapPhase[];
};

export type SystemDesignResult = {
  diagram_type: "class";
  mermaid_code: string;
  explanation: string;
};
