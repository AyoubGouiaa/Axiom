"use client";

import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import AxiomLogo from "@/components/logo/axiom-logo";
import Button from "@/components/ui/button";
import Container from "@/components/ui/container";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export default function Nav() {
  const [scrolled, setScrolled] = useState(false);
  const reduced = useReducedMotion();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <motion.header
      initial={reduced ? false : { opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.6, ease: EASE }}
      className={`fixed inset-x-0 top-0 z-40 border-b transition-colors duration-300 ${
        scrolled
          ? "border-bg-muted bg-bg-primary/70 backdrop-blur-md"
          : "border-transparent bg-transparent"
      }`}
    >
      <Container className="flex h-16 items-center justify-between">
        <AxiomLogo size={32} showWordmark />
        <Button href="#get-started" variant="primary" size="sm">
          Get Started
        </Button>
      </Container>
    </motion.header>
  );
}
