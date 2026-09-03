import type {
  ArchitectureResult,
  ArchitectureCandidate,
  ArchitectureComponent,
} from "@/lib/api/types";

function ComponentRow({ component }: { component: ArchitectureComponent }) {
  return (
    <div className="rounded-lg border border-bg-muted bg-bg-soft/30 px-4 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-sans text-[14px] font-medium text-text-primary">
          {component.name}
        </span>
        <span className="rounded-full border border-bg-muted bg-bg-warm/60 px-2 py-0.5 font-sans text-[10px] uppercase tracking-wider text-text-tertiary">
          {component.layer}
        </span>
      </div>
      <p className="mt-1.5 font-sans text-[13px] leading-relaxed text-text-secondary">
        {component.responsibility}
      </p>
      {component.technologies.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {component.technologies.map((t, i) => (
            <span
              key={i}
              className="rounded-md border border-bg-muted bg-bg-primary/60 px-2 py-0.5 font-sans text-[11px] text-text-secondary"
            >
              {t}
            </span>
          ))}
        </div>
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
    <div className="space-y-5">
      <div>
        <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
          Pattern
        </p>
        <p className="font-sans text-[14px] font-medium text-text-primary">
          {candidate.style}
        </p>
      </div>

      <p className="font-sans text-[14px] leading-relaxed text-text-secondary">
        {candidate.overview}
      </p>

      <div>
        <p className="mb-2 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
          Components
        </p>
        <div className="space-y-2">
          {candidate.components.map((c, i) => (
            <ComponentRow key={i} component={c} />
          ))}
        </div>
      </div>

      {candidate.data_flow.length > 0 && (
        <div>
          <p className="mb-2 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Data flow
          </p>
          <ol className="space-y-1.5">
            {candidate.data_flow.map((flow, i) => (
              <li
                key={i}
                className="flex gap-2 font-sans text-[13px] leading-relaxed text-text-secondary"
              >
                <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-text-tertiary/40" />
                {flow}
              </li>
            ))}
          </ol>
        </div>
      )}

      {candidate.decisions.length > 0 && (
        <div>
          <p className="mb-2 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Key decisions
          </p>
          <div className="space-y-2">
            {candidate.decisions.map((d, i) => (
              <div
                key={i}
                className="rounded-lg border border-bg-muted bg-bg-soft/30 px-4 py-3"
              >
                <p className="font-sans text-[13px] font-medium text-text-primary">
                  {d.decision}
                </p>
                {d.rationale && (
                  <p className="mt-1 font-sans text-[13px] leading-relaxed text-text-secondary">
                    {d.rationale}
                  </p>
                )}
                {d.tradeoffs.length > 0 && (
                  <ul className="mt-2 space-y-0.5">
                    {d.tradeoffs.map((t, j) => (
                      <li
                        key={j}
                        className="flex gap-2 font-sans text-[12px] text-text-tertiary"
                      >
                        <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-text-tertiary/40" />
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
    <div className="space-y-6">
      <ArchitectureSection candidate={content.selected_architecture} />

      {content.selection_reason && (
        <div className="rounded-xl border border-bg-muted bg-bg-soft/40 px-5 py-4">
          <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Why this architecture
          </p>
          <p className="font-sans text-[14px] leading-relaxed text-text-secondary">
            {content.selection_reason}
          </p>
        </div>
      )}

      {content.candidates.length > 1 && (
        <details className="group">
          <summary className="cursor-pointer font-sans text-[13px] text-text-tertiary transition-colors hover:text-text-primary">
            View other considered architectures ({content.candidates.length - 1}
            )
          </summary>
          <div className="mt-4 space-y-6 border-t border-bg-muted pt-4">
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
