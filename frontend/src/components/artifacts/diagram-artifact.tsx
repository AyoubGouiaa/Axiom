"use client";

import { useEffect, useRef, useState } from "react";
import type { SystemDesignResult } from "@/lib/api/types";

let mermaidIdCounter = 0;

export default function DiagramArtifact({
  content,
}: {
  content: SystemDesignResult;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [rendered, setRendered] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!containerRef.current || rendered) return;

    let cancelled = false;

    async function renderDiagram() {
      try {
        const mermaid = (await import("mermaid")).default;

        mermaid.initialize({
          startOnLoad: false,
          theme: "base",
          themeVariables: {
            primaryColor: "#ede5d6",
            primaryTextColor: "#221c12",
            primaryBorderColor: "#ded3bf",
            lineColor: "#a4977f",
            secondaryColor: "#f6f0e6",
            tertiaryColor: "#e8decd",
            fontFamily: "Space Grotesk, ui-sans-serif, system-ui, sans-serif",
            fontSize: "14px",
          },
          securityLevel: "strict",
          flowchart: { curve: "basis", htmlLabels: true },
          class: { htmlLabels: true },
        });

        const id = `axiom-diagram-${++mermaidIdCounter}`;
        const { svg } = await mermaid.render(id, content.mermaid_code);

        if (!cancelled && containerRef.current) {
          containerRef.current.innerHTML = svg;
          setRendered(true);
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to render diagram"
          );
        }
      }
    }

    renderDiagram();
    return () => {
      cancelled = true;
    };
  }, [content.mermaid_code, rendered]);

  if (error) {
    return (
      <div className="space-y-3">
        <p className="font-sans text-[15px] leading-relaxed text-text-secondary">
          {content.explanation}
        </p>
        <div className="rounded-xl border border-error/20 bg-error-soft/30 px-5 py-4">
          <p className="font-sans text-[14px] text-error">
            The diagram could not be rendered.
          </p>
          <details className="mt-2">
            <summary className="cursor-pointer font-sans text-[13px] text-text-tertiary hover:text-text-secondary">
              View diagram source
            </summary>
            <pre className="mt-2 overflow-x-auto whitespace-pre-wrap rounded-lg bg-bg-primary p-3 font-mono text-[13px] text-text-secondary">
              {content.mermaid_code}
            </pre>
          </details>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {content.explanation && (
        <p className="font-sans text-[15px] leading-relaxed text-text-secondary">
          {content.explanation}
        </p>
      )}
      <div className="overflow-x-auto rounded-xl border border-bg-muted bg-bg-warm/30 p-4">
        <div ref={containerRef} className="flex justify-center" />
        {!rendered && !error && (
          <p className="text-center font-sans text-[14px] text-text-tertiary italic">
            Rendering diagram…
          </p>
        )}
      </div>
    </div>
  );
}
