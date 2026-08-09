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
        <div className="mb-10 flex items-center gap-5 text-text-primary md:mb-12">
          <AxiomLogo size={88} variant="hero" />
          <span className="font-sans text-3xl font-medium uppercase tracking-[0.5em] text-text-primary">
            AXIOM
          </span>
        </div>

        <Fade delay={0.6}>
          <h1 className="mx-auto max-w-4xl font-serif italic font-medium text-[clamp(3rem,8vw,5.5rem)] leading-[1.08] text-text-primary">
            Turn ideas into engineering plans
          </h1>
        </Fade>

        <Fade delay={0.8}>
          <p className="mx-auto mt-8 max-w-xl text-lg leading-relaxed text-text-secondary md:text-2xl">
            From project idea to implementation roadmap.
          </p>
        </Fade>

        <Fade delay={1.0} className="mt-12">
          <Button href="/auth" variant="primary" size="lg" withArrow>
            Get Started
          </Button>
        </Fade>

        <Fade delay={1.2} className="mt-20 w-full md:mt-24">
          <WorkflowVisual />
        </Fade>
      </div>
    </section>
  );
}
