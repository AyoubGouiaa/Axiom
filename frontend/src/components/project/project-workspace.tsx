"use client";

import { useState } from "react";
import IdeaComposer from "@/components/dashboard/idea-composer";

type ProjectWorkspaceProps = {
  idea: string;
};

/**
 * LLM-style workspace for an existing project.
 *
 * Shows the user's initial idea as the only message so far, with the composer
 * anchored at the bottom. Submitting is intentionally inert until the
 * LangGraph phase — nothing is persisted or faked here.
 */
export default function ProjectWorkspace({ idea }: ProjectWorkspaceProps) {
  const [message, setMessage] = useState("");

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl px-4 py-8 sm:px-6">
          <p className="mb-5 text-center font-sans text-[11px] uppercase tracking-[0.2em] text-text-tertiary/70">
            Project history
          </p>

          <div className="flex justify-end">
            <div className="max-w-[80%] sm:max-w-[70%]">
              <p className="mb-1.5 text-right font-sans text-xs uppercase tracking-[0.2em] text-text-tertiary/70">
                You
              </p>
              <div className="rounded-2xl rounded-br-sm bg-accent px-5 py-3.5 text-[15px] leading-relaxed text-bg-primary shadow-warm">
                {idea}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="mx-auto w-full max-w-3xl shrink-0 px-4 pb-5 sm:px-6">
        <IdeaComposer
          value={message}
          onChange={setMessage}
          placeholder="Type a message…"
        />
      </div>
    </div>
  );
}
