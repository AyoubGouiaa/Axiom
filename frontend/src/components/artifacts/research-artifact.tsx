import type { ResearchResult, ResearchPaper } from "@/lib/api/types";
import ExternalLink from "@/components/ui/external-link";

const SOURCE_LABELS: Record<string, string> = {
  journal: "Journal",
  conference: "Conference",
  preprint: "Preprint",
  book: "Book",
  documentation: "Documentation",
  website: "Website",
  other: "Other",
};

function PaperCard({ paper }: { paper: ResearchPaper }) {
  return (
    <div className="rounded-xl border border-bg-muted bg-bg-warm/50 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <h4 className="font-sans text-[15px] font-medium leading-snug text-text-primary">
          {paper.title}
        </h4>
        <span className="shrink-0 rounded-full border border-bg-muted bg-bg-soft/60 px-2.5 py-0.5 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
          {SOURCE_LABELS[paper.source_type] ?? paper.source_type}
        </span>
      </div>

      {paper.authors.length > 0 && (
        <p className="mt-2 font-sans text-[13px] text-text-secondary">
          {paper.authors.join(", ")}
        </p>
      )}

      {(paper.publication_date || paper.publisher) && (
        <p className="mt-1 font-sans text-[12px] text-text-tertiary">
          {[paper.publisher, paper.publication_date].filter(Boolean).join(" · ")}
        </p>
      )}

      <p className="mt-3 font-sans text-[14px] leading-relaxed text-text-secondary">
        {paper.summary}
      </p>

      {paper.findings.length > 0 && (
        <div className="mt-3">
          <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Key findings
          </p>
          <ul className="space-y-1">
            {paper.findings.map((f, i) => (
              <li
                key={i}
                className="flex gap-2 font-sans text-[13px] leading-relaxed text-text-secondary"
              >
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-text-tertiary/50" />
                {f}
              </li>
            ))}
          </ul>
        </div>
      )}

      {paper.relevance && (
        <p className="mt-3 rounded-lg bg-bg-soft/50 px-3.5 py-2.5 font-sans text-[13px] leading-relaxed text-text-secondary italic">
          {paper.relevance}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-3">
        <ExternalLink href={paper.url}>Read paper</ExternalLink>
      </div>
    </div>
  );
}

export default function ResearchArtifact({
  content,
}: {
  content: ResearchResult;
}) {
  if (content.papers.length === 0) {
    return (
      <p className="font-sans text-[14px] text-text-tertiary italic">
        No research papers found.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {content.papers.map((paper, i) => (
        <PaperCard key={i} paper={paper} />
      ))}
    </div>
  );
}
