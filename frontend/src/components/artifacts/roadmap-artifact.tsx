import type { RoadmapResult, RoadmapPhase, RoadmapStep } from "@/lib/api/types";

function StepCard({ step }: { step: RoadmapStep }) {
  return (
    <div className="rounded-lg border border-bg-muted bg-bg-soft/30 px-4 py-3">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-bg-muted bg-bg-primary font-sans text-[11px] font-medium text-text-tertiary">
          {step.step_number}
        </span>
        <div className="min-w-0 flex-1">
          <h5 className="font-sans text-[14px] font-medium text-text-primary">
            {step.title}
          </h5>
          <p className="mt-1 font-sans text-[13px] leading-relaxed text-text-secondary">
            {step.explanation}
          </p>

          {step.tasks.length > 0 && (
            <ul className="mt-2 space-y-1">
              {step.tasks.map((task, i) => (
                <li
                  key={i}
                  className="flex gap-2 font-sans text-[13px] leading-relaxed text-text-secondary"
                >
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-text-tertiary/50" />
                  {task}
                </li>
              ))}
            </ul>
          )}

          {step.expected_result && (
            <p className="mt-2 font-sans text-[12px] text-text-tertiary italic">
              Expected result: {step.expected_result}
            </p>
          )}

          {step.completion_criteria && (
            <p className="mt-1 font-sans text-[12px] text-text-tertiary italic">
              Done when: {step.completion_criteria}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

function PhaseSection({ phase }: { phase: RoadmapPhase }) {
  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3">
        <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent font-sans text-[12px] font-medium text-bg-primary">
          {phase.phase_number}
        </span>
        <div>
          <h4 className="font-sans text-[15px] font-medium text-text-primary">
            {phase.title}
          </h4>
          <p className="mt-1 font-sans text-[13px] leading-relaxed text-text-secondary">
            {phase.description}
          </p>
        </div>
      </div>

      {phase.goal && (
        <div className="ml-10 rounded-lg bg-bg-soft/40 px-4 py-2.5">
          <p className="mb-0.5 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Goal
          </p>
          <p className="font-sans text-[13px] leading-relaxed text-text-secondary">
            {phase.goal}
          </p>
        </div>
      )}

      {phase.prerequisites.length > 0 && (
        <div className="ml-10">
          <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Prerequisites
          </p>
          <ul className="space-y-0.5">
            {phase.prerequisites.map((p, i) => (
              <li
                key={i}
                className="flex gap-2 font-sans text-[12px] text-text-tertiary"
              >
                <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-text-tertiary/40" />
                {p}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="ml-10 space-y-3">
        {phase.steps.map((step) => (
          <StepCard key={step.step_number} step={step} />
        ))}
      </div>

      {phase.completion_criteria && (
        <div className="ml-10 rounded-lg border border-bg-muted bg-bg-soft/30 px-4 py-2.5">
          <p className="font-sans text-[12px] text-text-tertiary italic">
            Phase complete when: {phase.completion_criteria}
          </p>
        </div>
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
    <div className="space-y-6">
      {content.project_goal && (
        <div className="rounded-xl border border-bg-muted bg-bg-soft/40 px-5 py-4">
          <p className="mb-1 font-sans text-[11px] uppercase tracking-wider text-text-tertiary">
            Project goal
          </p>
          <p className="font-sans text-[14px] leading-relaxed text-text-secondary">
            {content.project_goal}
          </p>
        </div>
      )}

      {content.overview && (
        <p className="font-sans text-[14px] leading-relaxed text-text-secondary">
          {content.overview}
        </p>
      )}

      <div className="space-y-8">
        {content.phases.map((phase) => (
          <PhaseSection key={phase.phase_number} phase={phase} />
        ))}
      </div>
    </div>
  );
}
