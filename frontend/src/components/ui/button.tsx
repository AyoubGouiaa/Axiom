"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

// Declared at module level so it isn't recreated on every render
const MotionLink = motion.create(Link);

const VARIANT_CLASSES = {
  primary:
    "bg-accent text-bg-primary border border-bg-muted/0 hover:bg-bg-primary hover:text-text-primary hover:border-bg-muted",
  secondary:
    "border border-bg-muted bg-bg-warm text-text-primary hover:border-text-tertiary/40 hover:bg-bg-soft",
  ghost: "text-text-primary hover:text-accent",
} as const;

const SIZE_CLASSES = {
  sm: "h-9 px-4 text-sm",
  md: "h-11 px-6 text-[15px]",
  lg: "h-15 px-10 text-base",
} as const;

type ButtonProps = {
  children: ReactNode;
  variant?: keyof typeof VARIANT_CLASSES;
  size?: keyof typeof SIZE_CLASSES;
  href?: string;
  withArrow?: boolean;
  className?: string;
};

export default function Button({
  children,
  variant = "primary",
  size = "md",
  href,
  withArrow = false,
  className,
}: ButtonProps) {
  const reduced = useReducedMotion();

  const arrow = withArrow && (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1"
    >
      <path d="M5 12h14" />
      <path d="m13 6 6 6-6 6" />
    </svg>
  );

  const classes = `group inline-flex items-center justify-center gap-2 rounded-full font-sans font-medium transition-colors duration-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary ${VARIANT_CLASSES[variant]
    } ${SIZE_CLASSES[size]} ${className ?? ""}`;

  if (href) {
    const isInternal = href.startsWith("/");
    if (reduced) {
      return isInternal ? (
        <Link href={href} className={classes}>
          {children}
          {arrow}
        </Link>
      ) : (
        <a href={href} className={classes}>
          {children}
          {arrow}
        </a>
      );
    }
    return isInternal ? (
      <MotionLink
        href={href}
        className={classes}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        transition={{ duration: 0.25, ease: EASE }}
      >
        {children}
        {arrow}
      </MotionLink>
    ) : (
      <motion.a
        href={href}
        className={classes}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        transition={{ duration: 0.25, ease: EASE }}
      >
        {children}
        {arrow}
      </motion.a>
    );
  }

  if (reduced) {
    return (
      <button type="button" className={classes}>
        {children}
        {arrow}
      </button>
    );
  }

  return (
    <motion.button
      type="button"
      className={classes}
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      transition={{ duration: 0.25, ease: EASE }}
    >
      {children}
      {arrow}
    </motion.button>
  );
}
