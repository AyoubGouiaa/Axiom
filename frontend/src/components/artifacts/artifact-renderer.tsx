import type { ArtifactRead } from "@/lib/api/types";
import {
  isResearchResult,
  isDatasetResult,
  isArchitectureResult,
  isRoadmapResult,
  isSystemDesignResult,
} from "@/lib/artifact-guards";
import ResearchArtifact from "./research-artifact";
import DatasetArtifact from "./dataset-artifact";
import ArchitectureArtifact from "./architecture-artifact";
import RoadmapArtifact from "./roadmap-artifact";
import DiagramArtifact from "./diagram-artifact";

const SECTION_ORDER: ArtifactRead["artifact_type"][] = [
  "RESEARCH_PAPERS",
  "DATASETS",
  "ARCHITECTURE",
  "ROADMAP",
  "DIAGRAM",
];

const SECTION_LABELS: Record<string, string> = {
  RESEARCH_PAPERS: "Research",
  DATASETS: "Datasets",
  ARCHITECTURE: "Architecture",
  ROADMAP: "Roadmap",
  DIAGRAM: "System Design",
};

function RenderArtifact({ artifact }: { artifact: ArtifactRead }) {
  if (isResearchResult(artifact)) {
    return <ResearchArtifact content={artifact.content} />;
  }
  if (isDatasetResult(artifact)) {
    return <DatasetArtifact content={artifact.content} />;
  }
  if (isArchitectureResult(artifact)) {
    return <ArchitectureArtifact content={artifact.content} />;
  }
  if (isRoadmapResult(artifact)) {
    return <RoadmapArtifact content={artifact.content} />;
  }
  if (isSystemDesignResult(artifact)) {
    return <DiagramArtifact content={artifact.content} />;
  }

  return (
    <p className="font-sans text-[13px] text-text-tertiary italic">
      Unknown artifact type: {artifact.artifact_type}
    </p>
  );
}

export default function ArtifactRenderer({
  artifacts,
}: {
  artifacts: ArtifactRead[];
}) {
  const byType = new Map<string, ArtifactRead>();
  for (const a of artifacts) {
    byType.set(a.artifact_type, a);
  }

  return (
    <div className="space-y-16">
      {SECTION_ORDER.map((type) => {
        const artifact = byType.get(type);
        if (!artifact) return null;

        return (
          <section key={type} className="border-t border-bg-muted pt-10">
            <h3 className="font-serif italic font-semibold leading-tight text-text-primary text-[clamp(1.85rem,4vw,2.5rem)]">
              {SECTION_LABELS[type]}
            </h3>
            <div className="mt-9">
              <RenderArtifact artifact={artifact} />
            </div>
          </section>
        );
      })}
    </div>
  );
}
