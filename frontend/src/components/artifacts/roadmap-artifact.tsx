import type { RoadmapResult, RoadmapPhase, RoadmapStep } from "@/lib/api/types";

function Step({ step }: { step: RoadmapStep }) {
  return (
    <div className="flex items-start gap-3.5">
      <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-bg-muted font-sans text-[12px] font-semibold text-text-tertiary">
        {step.step_number}
      </span>
      <div className="min-w-0">
        <h5 className="font-sans text-[15px] font-semibold text-text-primary">
          {step.title}
        </h5>
        <p className="mt-1 max-w-3xl font-sans text-[15px] leading-[1.7] text-text-secondary">
          {step.explanation}
        </p>

        {step.tasks.length > 0 && (
          <ul className="mt-2.5 space-y-1.5">
            {step.tasks.map((task, i) => (
              <li
                key={i}
                className="flex gap-2.5 font-sans text-[14px] leading-relaxed text-text-secondary"
              >
                <span className="mt-[0.45em] h-1 w-1 shrink-0 rounded-full bg-text-tertiary/50" />
                <span className="max-w-3xl">{task}</span>
              </li>
            ))}
          </ul>
        )}

        {step.expected_result && (
          <p className="mt-2.5 font-sans text-[13px] italic leading-relaxed text-text-tertiary">
            Expected result: {step.expected_result}
          </p>
        )}
        {step.completion_criteria && (
          <p className="mt-1 font-sans text-[13px] italic leading-relaxed text-text-tertiary">
            Done when: {step.completion_criteria}
          </p>
        )}
      </div>
    </div>
  );
}

function PhaseSection({ phase }: { phase: RoadmapPhase }) {
  return (
    <div className="space-y-5">
      <div className="flex items-start gap-3.5">
        <span className="mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent font-sans text-[13px] font-semibold text-bg-primary">
          {phase.phase_number}
        </span>
        <div className="min-w-0">
          <h4 className="font-sans text-[17px] font-semibold leading-snug text-text-primary">
            {phase.title}
          </h4>
          <p className="mt-1 max-w-3xl font-sans text-[15px] leading-[1.7] text-text-secondary">
            {phase.description}
          </p>
        </div>
      </div>

      {phase.goal && (
        <div className="ml-[1.75rem] max-w-3xl">
          <p className="mb-1 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Goal
          </p>
          <p className="font-sans text-[15px] leading-[1.7] text-text-secondary">
            {phase.goal}
          </p>
        </div>
      )}

      {phase.prerequisites.length > 0 && (
        <div className="ml-[1.75rem] max-w-3xl">
          <p className="mb-2 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Prerequisites
          </p>
          <ul className="space-y-1.5">
            {phase.prerequisites.map((p, i) => (
              <li
                key={i}
                className="flex gap-2.5 font-sans text-[14px] leading-relaxed text-text-tertiary"
              >
                <span className="mt-[0.45em] h-1 w-1 shrink-0 rounded-full bg-text-tertiary/40" />
                <span>{p}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="ml-[1.125rem] space-y-6 border-l border-bg-muted pl-6">
        {phase.steps.map((step) => (
          <Step key={step.step_number} step={step} />
        ))}
      </div>

      {phase.completion_criteria && (
        <p className="ml-[1.75rem] max-w-3xl border-l-2 border-bg-muted pl-4 font-sans text-[14px] italic leading-relaxed text-text-tertiary">
          Phase complete when: {phase.completion_criteria}
        </p>
      )}
    </div>
  );
}

export default function RoadmapArtifact({
  content,
}: {
  content: RoadmapResult;
}) {
  return (
    <div className="space-y-10">
      {content.project_goal && (
        <div className="max-w-3xl">
          <p className="mb-1 font-sans text-[12px] font-bold uppercase tracking-[0.18em] text-text-tertiary">
            Project goal
          </p>
          <p className="font-sans text-[17px] font-semibold leading-snug text-text-primary">
            {content.project_goal}
          </p>
        </div>
      )}

      {content.overview && (
        <p className="max-w-3xl font-sans text-[15px] leading-[1.75] text-text-secondary">
          {content.overview}
        </p>
      )}

      <div className="space-y-12">
        {content.phases.map((phase) => (
          <PhaseSection key={phase.phase_number} phase={phase} />
        ))}
      </div>
    </div>
  );
}