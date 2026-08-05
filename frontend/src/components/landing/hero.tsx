"use client";

import type { ReactNode } from "react";
import { motion, useReducedMotion } from "motion/react";
import AxiomLogo from "@/components/logo/axiom-logo";
import Button from "@/components/ui/button";
import WorkflowVisual from "@/components/landing/workflow-visual";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

type FadeProps = {
  delay: number;
  children: ReactNode;
  className?: string;
};

function Fade({ delay, children, className }: FadeProps) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      initial={reduced ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8, delay, ease: EASE }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export default function Hero() {
  return (
    <section className="relative flex min-h-screen flex-col items-center justify-center px-6 pb-20 pt-28 text-center">
      <div className="flex w-full flex-col items-center">
        <div className="mb-8 text-text-primary md:mb-10">
          <AxiomLogo size={88} variant="hero" />
        </div>

        <Fade delay={0.6}>
          <h1 className="mx-auto max-w-3xl font-serif italic text-[clamp(2.75rem,7vw,4.5rem)] leading-[1.08] text-text-primary">
            Plan your next software project with AI
          </h1>
        </Fade>

        <Fade delay={0.8}>
          <p className="mx-auto mt-6 max-w-xl text-base leading-relaxed text-text-primary md:text-lg">
            From project idea to implementation roadmap.
          </p>
        </Fade>

        <Fade delay={1.0} className="mt-10 flex items-center justify-center gap-4">
          <Button href="#get-started" variant="primary" size="lg">
            Get Started
          </Button>
          <Button href="#workflow" variant="ghost" size="lg">
            See how it works
          </Button>
        </Fade>

        <Fade delay={1.2} className="mt-16 w-full md:mt-20">
          <WorkflowVisual />
        </Fade>
      </div>
    </section>
  );
}
