"use client";

import { useReducedMotion } from "motion/react";
import PixelBlast from "./pixel-blast";

export default function DotBackground() {
  const reduced = useReducedMotion() === true;

  return (
    <div
      className="pointer-events-none fixed inset-0 -z-10"
      aria-hidden="true"
    >
      <PixelBlast
        variant="square"
        pixelSize={4}
        color="#3a2f1f"
        patternScale={4}
        patternDensity={0.65}
        enableRipples
        rippleSpeed={0.6}
        rippleThickness={0.29}
        rippleIntensityScale={1.0}
        speed={reduced ? 0 : 0.8}
        transparent
        edgeFade={0.45}
        opacity={0.6}
      />
    </div>
  );
}
