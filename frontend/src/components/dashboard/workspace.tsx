"use client";

import { Fragment, type Ref } from "react";
import AxiomLogo from "@/components/logo/axiom-logo";
import IdeaComposer, { type IdeaComposerHandle } from "./idea-composer";

const PHASES = ["Knowledge", "Dataset", "Roadmap", "System Design"];

type WorkspaceProps = {
  value: string;
  onChange: (value: string) => void;
  onSubmit?: (value: string) => void;
  textareaRef?: Ref<IdeaComposerHandle>;
  submitting?: boolean;
  submitError?: string | null;
};

export default function Workspace({
  value,
  onChange,
  onSubmit,
  textareaRef,
  submitting = false,
  submitError = null,
}: WorkspaceProps) {
  return (
    <div className="flex min-h-full w-full flex-col">
      <div className="flex w-full flex-1 flex-col items-center justify-center gap-8 px-6 pt-24 text-center sm:pt-28">
        <div className="flex flex-col items-center gap-4">
          <AxiomLogo size={88} variant="hero" className="justify-center" />
          <span className="font-sans text-2xl font-medium uppercase tracking-[0.5em] text-text-primary md:text-3xl">
            AXIOM
          </span>
        </div>
        <div>
          <h1 className="font-serif italic font-medium text-[clamp(2.75rem,6vw,4.25rem)] leading-[1.05] text-text-primary">
            What are we building today?
          </h1>
          <p className="mx-auto mt-5 max-w-xl font-sans text-[17px] leading-relaxed text-text-secondary">
            Describe your project in plain language — AXIOM turns it into a
            complete engineering plan.
          </p>
        </div>
      </div>

      <div className="mx-auto w-full max-w-4xl px-4 pb-6 pt-12 sm:px-8 sm:pb-10">
        <IdeaComposer
          value={value}
          onChange={onChange}
          onSubmit={onSubmit}
          textareaRef={textareaRef}
          disabled={submitting}
        />
        {submitError && (
          <p
            role="alert"
            className="mt-3 text-center font-sans text-[13px] text-red-500/80"
          >
            {submitError}
          </p>
        )}
        <div className="mt-5 flex flex-wrap items-center justify-center gap-x-3 gap-y-2">
          {PHASES.map((phase, i) => (
            <Fragment key={phase}>
              <span className="font-sans text-[11px] uppercase tracking-[0.2em] text-text-tertiary/70">
                {phase}
              </span>
              {i < PHASES.length - 1 && (
                <span aria-hidden="true" className="h-px w-4 bg-bg-muted" />
              )}
            </Fragment>
          ))}
        </div>
      </div>
    </div>
  );
}

