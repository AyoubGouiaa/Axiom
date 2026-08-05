"use client";

import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

const VARIANT_CLASSES = {
  primary: "bg-accent text-bg-primary hover:bg-accent-hover",
  secondary:
    "border border-bg-muted bg-bg-warm text-text-primary hover:border-text-tertiary/40 hover:bg-bg-soft",
  ghost: "text-text-primary hover:text-accent",
} as const;

const SIZE_CLASSES = {
  sm: "h-9 px-4 text-sm",
  md: "h-11 px-6 text-[15px]",
  lg: "h-12 px-7 text-base",
} as const;

type ButtonProps = {
  children: ReactNode;
  variant?: keyof typeof VARIANT_CLASSES;
  size?: keyof typeof SIZE_CLASSES;
  href?: string;
  className?: string;
};

export default function Button({
  children,
  variant = "primary",
  size = "md",
  href,
  className,
}: ButtonProps) {
  const reduced = useReducedMotion();

  const classes = `inline-flex items-center justify-center gap-2 rounded-full font-sans font-medium transition-colors duration-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-primary ${
    VARIANT_CLASSES[variant]
  } ${SIZE_CLASSES[size]} ${className ?? ""}`;

  if (href) {
    if (reduced) {
      return (
        <a href={href} className={classes}>
          {children}
        </a>
      );
    }
    return (
      <motion.a
        href={href}
        className={classes}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.98 }}
        transition={{ duration: 0.25, ease: EASE }}
      >
        {children}
      </motion.a>
    );
  }

  if (reduced) {
    return (
      <button type="button" className={classes}>
        {children}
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
    </motion.button>
  );
}
