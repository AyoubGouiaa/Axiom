import type { DatasetResult, DatasetEntry } from "@/lib/api/types";
import ExternalLink from "@/components/ui/external-link";

function Dataset({ dataset }: { dataset: DatasetEntry }) {
  const meta = [
    dataset.size ? `Size: ${dataset.size}` : null,
    dataset.format ? `Format: ${dataset.format}` : null,
    dataset.license ? `License: ${dataset.license}` : null,
  ].filter(Boolean);

  return (
    <article className="border-b border-bg-muted pb-12 last-of-type:border-0 last-of-type:pb-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1.5">
        <h4 className="font-sans text-[18px] font-semibold leading-snug tracking-tight text-text-primary sm:text-[20px]">
          {dataset.name}
        </h4>
        <span className="font-sans text-[11px] font-medium uppercase tracking-[0.16em] text-text-tertiary">
          {dataset.domain}
        </span>
      </div>

      {dataset.provider && (
        <p className="mt-2 font-sans text-[13px] leading-relaxed text-text-tertiary">
          {dataset.provider}
        </p>
      )}

      <p className="mt-4 max-w-3xl font-sans text-[15px] leading-[1.75] text-text-secondary">
        {dataset.description}
      </p>

      {meta.length > 0 && (
        <p className="mt-4 font-sans text-[13px] leading-relaxed text-text-tertiary">
          {meta.join(" · ")}
        </p>
      )}

      {dataset.characteristics.length > 0 && (
        <div className="mt-5">
          <p className="mb-2.5 font-sans text-[11px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Characteristics
          </p>
          <div className="flex flex-wrap gap-x-2 gap-y-1">
            {dataset.characteristics.map((c, i) => (
              <span
                key={i}
                className="rounded-full border border-bg-muted bg-bg-warm/50 px-2.5 py-0.5 font-sans text-[12px] text-text-secondary"
              >
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {dataset.use_case && (
        <p className="mt-5 max-w-3xl border-l-2 border-bg-muted pl-5 font-sans text-[14px] italic leading-[1.7] text-text-secondary">
          {dataset.use_case}
        </p>
      )}

      {dataset.relevance && (
        <p className="mt-4 max-w-3xl font-sans text-[14px] leading-[1.7] text-text-tertiary">
          Relevance: {dataset.relevance}
        </p>
      )}

      {dataset.access_info && (
        <p className="mt-2 font-sans text-[12px] text-text-tertiary">
          Access: {dataset.access_info}
        </p>
      )}

      <div className="mt-5">
        <ExternalLink href={dataset.url}>Open dataset</ExternalLink>
      </div>
    </article>
  );
}

export default function DatasetArtifact({
  content,
}: {
  content: DatasetResult;
}) {
  if (content.datasets.length === 0) {
    return (
      <p className="font-sans text-[15px] text-text-tertiary italic">
        No datasets found.
      </p>
    );
  }

  return (
    <div className="space-y-12">
      {content.datasets.map((dataset, i) => (
        <Dataset key={i} dataset={dataset} />
      ))}
    </div>
  );
}