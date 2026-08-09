import { GitHubIcon, GoogleIcon } from "./icons";

type SocialAuthButtonsProps = {
  disabled?: boolean;
};

const BUTTON_CLASSES =
  "inline-flex h-11 w-full items-center justify-center gap-2 rounded-xl border border-bg-muted bg-bg-warm/60 px-3 font-sans text-sm font-medium text-text-primary transition-colors duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary disabled:cursor-not-allowed disabled:opacity-70";

export default function SocialAuthButtons({
  disabled = true,
}: SocialAuthButtonsProps) {
  return (
    <div className="grid grid-cols-2 gap-3">
      <button
        type="button"
        disabled={disabled}
        title="Coming soon"
        className={BUTTON_CLASSES}
      >
        <GoogleIcon className="h-4 w-4 shrink-0" />
        Google
      </button>
      <button
        type="button"
        disabled={disabled}
        title="Coming soon"
        className={BUTTON_CLASSES}
      >
        <GitHubIcon className="h-4 w-4 shrink-0" />
        GitHub
      </button>
    </div>
  );
}
