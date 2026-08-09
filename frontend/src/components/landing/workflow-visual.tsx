const STEPS = [
  {
    key: "analyze",
    label: "Analyze",
    icon: (
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
    ),
  },
  {
    key: "plan",
    label: "Plan",
    icon: (
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="m12 3 8 4.5-8 4.5-8-4.5L12 3Z" />
        <path d="m4 12 8 4.5 8-4.5" />
        <path d="m4 16.5 8 4.5 8-4.5" />
      </svg>
    ),
  },
  {
    key: "build",
    label: "Build",
    icon: (
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M12 2.5 21.5 7.5v9L12 21.5 2.5 16.5v-9L12 2.5Z" />
        <path d="M2.5 7.5 12 12.5l9.5-5" />
        <path d="M12 12.5v9" />
      </svg>
    ),
  },
];

type Step = (typeof STEPS)[number];

function StepItem({ step, showConnector }: { step: Step; showConnector: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <span className="text-text-secondary">{step.icon}</span>
      <span className="font-sans text-2xl font-medium text-text-primary">
        {step.label}
      </span>
      {showConnector && (
        <span aria-hidden="true" className="ml-1 h-px w-6 bg-text-tertiary/30" />
      )}
    </div>
  );
}

export default function WorkflowVisual({ className }: { className?: string }) {
  return (
    <div
      id="workflow"
      className={`mx-auto flex max-w-3xl flex-wrap items-center justify-center gap-x-6 gap-y-4 rounded-2xl border border-bg-muted bg-bg-warm px-6 py-6 md:px-10 ${className ?? ""}`}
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
