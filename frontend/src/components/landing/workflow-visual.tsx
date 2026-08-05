const STEPS = [
  { key: "analyze", label: "ANALYZE" },
  { key: "plan", label: "PLAN" },
  { key: "build", label: "BUILD" },
];

type Step = (typeof STEPS)[number];

function StepItem({ step, showConnector }: { step: Step; showConnector: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span className="font-sans text-sm font-medium text-text-primary">
        {step.label}
      </span>
      {showConnector && (
        <span
          aria-hidden="true"
          className="h-px w-6 bg-text-tertiary/30"
        />
      )}
    </div>
  );
}

export default function WorkflowVisual({ className }: { className?: string }) {
  return (
    <div
      id="workflow"
      className={`mx-auto flex max-w-xl flex-wrap items-center justify-center gap-y-4 rounded-2xl border border-bg-muted bg-bg-warm px-6 py-6 md:px-10 ${className ?? ""}`}
    >
      {STEPS.map((step, index) => (
        <StepItem
          key={step.key}
          step={step}
          showConnector={index < STEPS.length - 1}
        />
      ))}
    </div>
  );
}
