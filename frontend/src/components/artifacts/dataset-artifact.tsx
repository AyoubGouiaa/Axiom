import type { DatasetResult, DatasetEntry } from "@/lib/api/types";
import ExternalLink from "@/components/ui/external-link";

function DatasetCard({ dataset }: { dataset: DatasetEntry }) {
  return (
    <div className="rounded-xl border border-bg-muted bg-bg-warm/50 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <h4 className="font-sans text-[15px] font-medium leading-snug text-text-primary">
          {dataset.name}
        </h4>
        <span className="shrink-0 rounded-full border border-bg-muted bg-bg-soft/60 px-2.5 py-0.5 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
          {dataset.domain}
        </span>
      </div>

      <p className="mt-1 font-sans text-[13px] text-text-secondary">
        {dataset.provider}
      </p>

      <p className="mt-3 font-sans text-[14px] leading-relaxed text-text-secondary">
        {dataset.description}
      </p>

      <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 font-sans text-[12px] text-text-tertiary">
        {dataset.size && <span>Size: {dataset.size}</span>}
        {dataset.format && <span>Format: {dataset.format}</span>}
        {dataset.license && <span>License: {dataset.license}</span>}
      </div>

      {dataset.characteristics.length > 0 && (
        <div className="mt-3">
          <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Characteristics
          </p>
          <div className="flex flex-wrap gap-1.5">
            {dataset.characteristics.map((c, i) => (
              <span
                key={i}
                className="rounded-md border border-bg-muted bg-bg-soft/40 px-2 py-0.5 font-sans text-[12px] text-text-secondary"
              >
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {dataset.use_case && (
        <p className="mt-3 rounded-lg bg-bg-soft/50 px-3.5 py-2.5 font-sans text-[13px] leading-relaxed text-text-secondary italic">
          {dataset.use_case}
        </p>
      )}

      {dataset.relevance && (
        <p className="mt-2 font-sans text-[13px] leading-relaxed text-text-tertiary">
          {dataset.relevance}
        </p>
      )}

      {dataset.access_info && (
        <p className="mt-2 font-sans text-[12px] text-text-tertiary">
          Access: {dataset.access_info}
        </p>
      )}

      <div className="mt-4">
        <ExternalLink href={dataset.url}>Open dataset</ExternalLink>
      </div>
    </div>
  );
}

export default function DatasetArtifact({
  content,
}: {
  content: DatasetResult;
}) {
  if (content.datasets.length === 0) {
    return (
      <p className="font-sans text-[14px] text-text-tertiary italic">
        No datasets found.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {content.datasets.map((dataset, i) => (
        <DatasetCard key={i} dataset={dataset} />
      ))}
    </div>
  );
}
