import type {
  ArchitectureResult,
  ArchitectureCandidate,
  ArchitectureComponent,
} from "@/lib/api/types";

function ComponentRow({ component }: { component: ArchitectureComponent }) {
  return (
    <div className="py-3.5">
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
        <span className="font-sans text-[15px] font-semibold text-text-primary">
          {component.name}
        </span>
        <span className="font-sans text-[11px] font-medium uppercase tracking-[0.16em] text-text-tertiary">
          {component.layer}
        </span>
      </div>
      <p className="mt-1 max-w-3xl font-sans text-[15px] leading-[1.7] text-text-secondary">
        {component.responsibility}
      </p>
      {component.technologies.length > 0 && (
        <p className="mt-1.5 font-sans text-[13px] leading-relaxed text-text-tertiary">
          <span className="font-semibold uppercase tracking-[0.12em]">
            Tech
          </span>
          <span className="mx-1.5 text-bg-muted">·</span>
          {component.technologies.join(" · ")}
        </p>
      )}
    </div>
  );
}

function ArchitectureSection({
  candidate,
}: {
  candidate: ArchitectureCandidate;
}) {
  return (
    <div className="space-y-9">
      <div>
        <p className="mb-1 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
          Pattern
        </p>
        <p className="font-sans text-[17px] font-semibold text-text-primary">
          {candidate.style}
        </p>
      </div>

      <p className="max-w-3xl font-sans text-[15px] leading-[1.75] text-text-secondary">
        {candidate.overview}
      </p>

      {candidate.components.length > 0 && (
        <div>
          <p className="mb-2 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Components
          </p>
          <div className="divide-y divide-bg-muted">
            {candidate.components.map((c, i) => (
              <ComponentRow key={i} component={c} />
            ))}
          </div>
        </div>
      )}

      {candidate.data_flow.length > 0 && (
        <div>
          <p className="mb-3 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Data flow
          </p>
          <ol className="space-y-2.5">
            {candidate.data_flow.map((flow, i) => (
              <li
                key={i}
                className="flex gap-3 font-sans text-[15px] leading-relaxed text-text-primary"
              >
                <span className="mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-bg-muted font-sans text-[12px] font-semibold text-text-tertiary">
                  {i + 1}
                </span>
                <span className="max-w-3xl">{flow}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {candidate.decisions.length > 0 && (
        <div>
          <p className="mb-3 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Key decisions
          </p>
          <div className="divide-y divide-bg-muted">
            {candidate.decisions.map((d, i) => (
              <div key={i} className="py-3.5">
                <p className="font-sans text-[15px] font-semibold text-text-primary">
                  {d.decision}
                </p>
                {d.rationale && (
                  <p className="mt-1 max-w-3xl font-sans text-[15px] leading-[1.7] text-text-secondary">
                    {d.rationale}
                  </p>
                )}
                {d.tradeoffs.length > 0 && (
                  <ul className="mt-2 space-y-1.5 pl-1">
                    {d.tradeoffs.map((t, j) => (
                      <li
                        key={j}
                        className="flex gap-2.5 font-sans text-[14px] leading-relaxed text-text-tertiary"
                      >
                        <span className="mt-[0.45em] h-1 w-1 shrink-0 rounded-full bg-text-tertiary/50" />
                        {t}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function ArchitectureArtifact({
  content,
}: {
  content: ArchitectureResult;
}) {
  return (
    <div className="space-y-10">
      <ArchitectureSection candidate={content.selected_architecture} />

      {content.selection_reason && (
        <div className="border-l-2 border-bg-muted pl-6">
          <p className="mb-1 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Why this architecture
          </p>
          <p className="max-w-3xl font-sans text-[15px] leading-[1.75] text-text-secondary">
            {content.selection_reason}
          </p>
        </div>
      )}

      {content.candidates.length > 1 && (
        <details className="group">
          <summary className="cursor-pointer font-sans text-[14px] font-medium text-text-tertiary transition-colors hover:text-text-primary">
            View other considered architectures ({content.candidates.length - 1}
            )
          </summary>
          <div className="mt-8 space-y-12 border-t border-bg-muted pt-8">
            {content.candidates
              .filter((c) => c !== content.selected_architecture)
              .map((candidate, i) => (
                <div key={i}>
                  <ArchitectureSection candidate={candidate} />
                </div>
              ))}
          </div>
        </details>
      )}
    </div>
  );
}