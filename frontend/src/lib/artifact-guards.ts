import type {
  ArtifactRead,
  ResearchResult,
  DatasetResult,
  ArchitectureResult,
  RoadmapResult,
  SystemDesignResult,
} from "./api/types";

export function isResearchResult(
  artifact: ArtifactRead
): artifact is ArtifactRead & { content: ResearchResult } {
  return (
    artifact.artifact_type === "RESEARCH_PAPERS" &&
    Array.isArray(artifact.content.papers)
  );
}

export function isDatasetResult(
  artifact: ArtifactRead
): artifact is ArtifactRead & { content: DatasetResult } {
  return (
    artifact.artifact_type === "DATASETS" &&
    Array.isArray(artifact.content.datasets)
  );
}

export function isArchitectureResult(
  artifact: ArtifactRead
): artifact is ArtifactRead & { content: ArchitectureResult } {
  return (
    artifact.artifact_type === "ARCHITECTURE" &&
    Array.isArray(artifact.content.candidates) &&
    artifact.content.selected_architecture != null
  );
}

export function isRoadmapResult(
  artifact: ArtifactRead
): artifact is ArtifactRead & { content: RoadmapResult } {
  return (
    artifact.artifact_type === "ROADMAP" &&
    Array.isArray(artifact.content.phases)
  );
}

export function isSystemDesignResult(
  artifact: ArtifactRead
): artifact is ArtifactRead & { content: SystemDesignResult } {
  return (
    artifact.artifact_type === "DIAGRAM" &&
    typeof artifact.content.mermaid_code === "string"
  );
}
