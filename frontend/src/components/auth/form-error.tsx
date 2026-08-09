import { AlertIcon } from "./icons";

export default function FormError({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-xl border border-error/30 bg-error-soft px-4 py-3"
    >
      <AlertIcon className="mt-0.5 h-4.5 w-4.5 shrink-0 text-error" />
      <p className="font-sans text-sm leading-relaxed text-error">{message}</p>
    </div>
  );
}
