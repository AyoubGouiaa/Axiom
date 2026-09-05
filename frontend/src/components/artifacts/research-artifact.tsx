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

function Paper({ paper }: { paper: ResearchPaper }) {
  const metadata = [
    paper.authors.length > 0 ? paper.authors.join(", ") : null,
    [paper.publisher, paper.publication_date].filter(Boolean).join(" · ") ||
      null,
  ].filter(Boolean);

  return (
    <article className="border-b border-bg-muted pb-12 last-of-type:border-0 last-of-type:pb-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1.5">
        <h4 className="font-sans text-[18px] font-semibold leading-snug tracking-tight text-text-primary sm:text-[20px]">
          {paper.title}
        </h4>
        <span className="font-sans text-[11px] font-medium uppercase tracking-[0.16em] text-text-tertiary">
          {SOURCE_LABELS[paper.source_type] ?? paper.source_type}
        </span>
      </div>

      {metadata.length > 0 && (
        <p className="mt-2 font-sans text-[13px] leading-relaxed text-text-tertiary">
          {metadata.join(" · ")}
        </p>
      )}

      <p className="mt-4 max-w-3xl font-sans text-[15px] leading-[1.75] text-text-secondary">
        {paper.summary}
      </p>

      {paper.findings.length > 0 && (
        <div className="mt-6">
          <p className="mb-2.5 font-sans text-[11px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Key findings
          </p>
          <ul className="space-y-2.5">
            {paper.findings.map((f, i) => (
              <li
                key={i}
                className="flex gap-3 font-sans text-[14px] leading-relaxed text-text-primary"
              >
                <span className="mt-[0.5em] h-1.5 w-1.5 shrink-0 rounded-full bg-accent/40" />
                <span className="max-w-3xl">{f}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {paper.relevance && (
        <p className="mt-6 max-w-3xl border-l-2 border-bg-muted pl-5 font-sans text-[14px] italic leading-[1.7] text-text-tertiary">
          {paper.relevance}
        </p>
      )}

      <div className="mt-5">
        <ExternalLink href={paper.url}>Read paper</ExternalLink>
      </div>
    </article>
  );
}

export default function ResearchArtifact({
  content,
}: {
  content: ResearchResult;
}) {
  if (content.papers.length === 0) {
    return (
      <p className="font-sans text-[15px] text-text-tertiary italic">
        No research papers found.
      </p>
    );
  }

  return (
    <div className="space-y-12">
      {content.papers.map((paper, i) => (
        <Paper key={i} paper={paper} />
      ))}
    </div>
  );
}