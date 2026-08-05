"use client";

import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import AxiomLogo from "./axiom-logo";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

function ThinkingDots() {
  const reduced = useReducedMotion();
  return (
    <span className="inline-flex items-center gap-1.5" aria-hidden="true">
      {[0, 1, 2].map((i) => (
        <motion.span
          key={i}
          className="h-1 w-1 rounded-full bg-text-tertiary"
          animate={reduced ? { opacity: 0.6 } : { opacity: [0.25, 1, 0.25] }}
          transition={{
            duration: 1.2,
            repeat: Infinity,
            delay: i * 0.2,
            ease: "easeInOut",
          }}
        />
      ))}
    </span>
  );
}

type LogoLoaderProps = {
  show: boolean;
  label?: string;
};

export default function LogoLoader({
  show,
  label = "Thinking",
}: LogoLoaderProps) {
  const reduced = useReducedMotion();

  return (
    <AnimatePresence>
      {show && (
        <motion.div
          className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-10 bg-bg-primary"
          exit={{ opacity: 0 }}
          transition={{ duration: 0.6, ease: EASE }}
          role="status"
          aria-label="Loading"
        >
          <div className="relative flex items-center justify-center">
            <motion.span
              className="pointer-events-none absolute h-28 w-28 rounded-full border border-text-primary/15"
              animate={
                reduced
                  ? { opacity: 0.4 }
                  : { scale: [1, 1.5], opacity: [0.7, 0] }
              }
              transition={{ duration: 2.2, repeat: Infinity, ease: EASE }}
              aria-hidden="true"
            />
            <AxiomLogo size={88} variant="loading" />
          </div>
          <span className="flex items-center gap-2 font-sans text-xs uppercase tracking-[0.3em] text-text-tertiary">
            {label}
            <ThinkingDots />
          </span>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
