export type AuthMode = "signin" | "signup";

type ModeProps = {
  mode: AuthMode;
  onSwitch: (mode: AuthMode) => void;
};

const TABS: { key: AuthMode; label: string }[] = [
  { key: "signin", label: "Sign in" },
  { key: "signup", label: "Create account" },
];

export function AuthModeTabs({ mode, onSwitch }: ModeProps) {
  return (
    <div
      aria-label="Authentication mode"
      className="grid grid-cols-2 gap-1 rounded-full border border-bg-muted bg-bg-primary/70 p-1"
    >
      {TABS.map((tab) => {
        const active = mode === tab.key;
        return (
          <button
            key={tab.key}
            type="button"
            onClick={() => onSwitch(tab.key)}
            aria-pressed={active}
            className={`h-9 rounded-full font-sans text-sm font-medium transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
              active
                ? "bg-accent text-bg-primary"
                : "text-text-secondary hover:text-text-primary"
            }`}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}


