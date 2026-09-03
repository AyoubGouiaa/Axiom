type ExternalLinkProps = {
  href: string;
  children: React.ReactNode;
  className?: string;
};

export default function ExternalLink({
  href,
  children,
  className,
}: ExternalLinkProps) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={`inline-flex items-center gap-1 text-accent underline underline-offset-2 decoration-bg-muted/60 transition-colors duration-200 hover:decoration-accent hover:text-accent-hover ${className ?? ""}`}
    >
      {children}
      <svg
        aria-hidden="true"
        viewBox="0 0 12 12"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="h-3 w-3 shrink-0"
      >
        <path d="M3.5 8.5l5-5M4 3.5h4.5V8" />
      </svg>
    </a>
  );
}
