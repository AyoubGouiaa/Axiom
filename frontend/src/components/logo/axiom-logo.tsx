"use client";

import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";

const DURATION = 0.9;
const EASE: [number, number, number, number] = [0.65, 0, 0.35, 1];

const HEIGHT = 750;
const WIDTH = 782;

type RectState = {
  x: number;
  y: number;
  width: number;
  height: number;
};

const STATE_A: Record<string, RectState> = {
  "top-thin": { x: 357, y: 18, width: 9, height: 288 },
  "top-thick": { x: 389, y: 92, width: 25, height: 212 },
  "bottom-thick": { x: 374, y: 416, width: 26, height: 213 },
  "bottom-thin": { x: 422, y: 416, width: 7, height: 288 },
  "left-thick": { x: 151, y: 342, width: 213, height: 25 },
  "left-thin": { x: 74, y: 389, width: 290, height: 10 },
  "right-thin": { x: 431, y: 326, width: 288, height: 8 },
  "right-thick": { x: 431, y: 356, width: 213, height: 25 },
};

const STATE_B: Record<string, RectState> = {
  "top-thin": { x: 357, y: 93, width: 9, height: 213 },
  "top-thick": { x: 389, y: 15, width: 25, height: 289 },
  "bottom-thick": { x: 374, y: 416, width: 26, height: 289 },
  "bottom-thin": { x: 422, y: 416, width: 7, height: 213 },
  "left-thick": { x: 75, y: 342, width: 289, height: 25 },
  "left-thin": { x: 151, y: 389, width: 213, height: 10 },
  "right-thin": { x: 431, y: 326, width: 213, height: 8 },
  "right-thick": { x: 431, y: 356, width: 289, height: 25 },
};

const ORDER = [
  "top-thin",
  "top-thick",
  "bottom-thick",
  "bottom-thin",
  "left-thick",
  "left-thin",
  "right-thin",
  "right-thick",
];

type Variant = "static" | "hero" | "loading" | "thinking";

type AxiomLogoProps = {
  size?: number;
  variant?: Variant;
  showWordmark?: boolean;
  className?: string;
};

export default function AxiomLogo({
  size = 32,
  variant = "static",
  showWordmark = false,
  className,
}: AxiomLogoProps) {
  const reduced = useReducedMotion() === true;
  const [state, setState] = useState<"A" | "B">(
    variant === "hero" ? "B" : "A"
  );

  useEffect(() => {
    if (reduced) return;
    if (variant === "hero") {
      const id = requestAnimationFrame(() => setState("A"));
      return () => cancelAnimationFrame(id);
    }
    if (variant === "loading" || variant === "thinking") {
      const dwell = variant === "loading" ? 900 : 2200;
      const id = window.setInterval(
        () => setState((s) => (s === "A" ? "B" : "A")),
        dwell
      );
      return () => window.clearInterval(id);
    }
  }, [reduced, variant]);

  const target = reduced ? "A" : state;
  const initial = !reduced && variant === "hero" ? "B" : undefined;

  return (
    <span
      className={`inline-flex items-center gap-3 ${className ?? ""}`}
      aria-label="AXIOM"
    >
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        width={size}
        height={Math.round((size * HEIGHT) / WIDTH)}
        fill="currentColor"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        {ORDER.map((id) => {
          const rect = target === "A" ? STATE_A[id] : STATE_B[id];
          return (
            <motion.rect
              key={id}
              initial={initial === "B" ? STATE_B[id] : undefined}
              animate={rect}
              transition={{ duration: DURATION, ease: EASE }}
            />
          );
        })}
      </svg>
      {showWordmark && (
        <span className="font-sans text-sm font-medium uppercase tracking-[0.3em] text-text-primary">
          AXIOM
        </span>
      )}
    </span>
  );
}
