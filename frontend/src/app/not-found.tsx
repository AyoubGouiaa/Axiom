import Link from "next/link";
import Button from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-6 py-20 text-center">
      {/* Large 404 */}
      <p className="font-serif italic font-medium text-[clamp(6rem,20vw,12rem)] leading-none text-bg-muted select-none">
        404
      </p>

      {/* Heading */}
      <h1 className="mt-4 font-serif italic font-medium text-[clamp(1.5rem,4vw,2.5rem)] leading-[1.1] text-text-primary">
        Page not found
      </h1>

      <p className="mt-4 max-w-xs font-sans text-[15px] leading-relaxed text-text-secondary">
        The page you&apos;re looking for doesn&apos;t exist or has been moved.
      </p>

      <div className="mt-10 flex items-center gap-4">
        <Button href="/" variant="primary" size="md" withArrow>
          Go home
        </Button>
        <Link
          href="/dashboard"
          className="font-sans text-sm text-text-tertiary underline underline-offset-4 transition-colors duration-200 hover:text-text-primary"
        >
          Dashboard
        </Link>
      </div>
    </main>
  );
}
