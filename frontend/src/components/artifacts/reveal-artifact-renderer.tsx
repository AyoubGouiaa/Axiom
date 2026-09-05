"use client";

import { memo, useEffect, useRef } from "react";
import type { ArtifactRead } from "@/lib/api/types";
import ArtifactRenderer from "./artifact-renderer";

// Incremental word/line reveal.
//
// Instead of walking and re-writing the entire artifact DOM in one synchronous
// pass (and giving every word a delay that grows with the total word count),
// this implementation:
//   - collects candidate "line" elements (native querySelectorAll, read-only),
//   - observes them with IntersectionObserver, so a line is only split into
//     .rw word spans when it enters (or nears) the viewport,
//   - staggers each line's words by a SMALL, fixed ceiling that never grows
//     with the document size,
//   - runs every bulk step (observer registration, fallback completion,
//     visibility guarantee) as tiny time-sliced chunks across animation frames
//     so the main thread stays responsive,
//   - force-reveals any remaining .rw after a short hard fallback so no
//     content can stay at opacity 0.
const WORD_MS = 60;
const MAX_WORD_DELAY_MS = 400;
const FALLBACK_MS = 3000;
const TASK_BUDGET_MS = 12;
const VIEWPORT_ROOT_MARGIN = "240px 0px";

const LINE_TAGS = new Set([
  "H1",
  "H2",
  "H3",
  "H4",
  "H5",
  "H6",
  "P",
  "LI",
  "DT",
  "DD",
  "BLOCKQUOTE",
  "SUMMARY",
  "FIGCAPTION",
  "LABEL",
  "A",
  "STRONG",
  "EM",
  "B",
  "SPAN",
  "SMALL",
  "CODE",
  "PRE",
  "TD",
  "TH",
]);

const LINE_SELECTOR = Array.from(LINE_TAGS).join(",");

function hasDirectText(el: HTMLElement): boolean {
  for (const child of Array.from(el.childNodes)) {
    if (child.nodeType === Node.TEXT_NODE && (child.textContent ?? "").trim()) {
      return true;
    }
  }
  return false;
}

/** Collect "line" elements with direct bare text that are not already split. */
function collectLines(root: HTMLElement): HTMLElement[] {
  const nodes = root.querySelectorAll<HTMLElement>(LINE_SELECTOR);
  const lines: HTMLElement[] = [];
  for (const el of nodes) {
    if (el.closest("svg") || el.closest("script") || el.closest("style")) {
      continue;
    }
    if (el.querySelector(".rw")) continue;
    if (!hasDirectText(el)) continue;
    lines.push(el);
  }
  return lines;
}

/**
 * Split one line's bare text into .rw word spans and fade it in.
 *
 * The split touches only this element (bounded by the line's own length) and
 * the opacity change is deferred by one frame so the transparent state can be
 * painted before the transition starts. `instant` (used by the hard fallback)
 * skips the stagger.
 */
function splitLine(el: HTMLElement): HTMLSpanElement[] {
  const textNodes: Text[] = [];
  for (const child of Array.from(el.childNodes)) {
    if (child.nodeType === Node.TEXT_NODE && (child.textContent ?? "").trim()) {
      textNodes.push(child as Text);
    }
  }
  if (textNodes.length === 0) return [];

  const spans: HTMLSpanElement[] = [];
  for (const tn of textNodes) {
    const words = (tn.textContent ?? "").trim().split(/\s+/);
    const frag = document.createDocumentFragment();
    words.forEach((word, i) => {
      const span = document.createElement("span");
      span.className = "rw";
      span.textContent = word;
      spans.push(span);
      frag.appendChild(span);
      if (i < words.length - 1) {
        frag.appendChild(document.createTextNode(" "));
      }
    });
    tn.replaceWith(frag);
  }
  return spans;
}

function revealLine(el: HTMLElement, instant: boolean): void {
  const spans = splitLine(el);
  if (spans.length === 0) return;

  requestAnimationFrame(() => {
    if (instant) {
      for (const span of spans) {
        span.style.transition = "none";
        span.style.opacity = "1";
      }
      return;
    }
    spans.forEach((span, i) => {
      span.style.transitionDelay = `${Math.min(i * WORD_MS, MAX_WORD_DELAY_MS)}ms`;
      span.style.opacity = "1";
    });
  });
}

type RevealArtifactRendererProps = {
  artifacts: ArtifactRead[];
};

function RevealArtifactRenderer({ artifacts }: RevealArtifactRendererProps) {
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = rootRef.current;
    if (!root || typeof window === "undefined") return;

    // Reduced motion: never touch the DOM, content stays fully visible.
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const revealed = new WeakSet<HTMLElement>();
    const rafIds = new Set<number>();

    const chunked = <T,>(items: readonly T[], fn: (item: T) => void, onDone?: () => void) => {
      let i = 0;
      const step = () => {
        const deadline = performance.now() + TASK_BUDGET_MS;
        while (i < items.length && performance.now() < deadline) {
          fn(items[i]);
          i += 1;
        }
        if (i < items.length) {
          rafIds.add(requestAnimationFrame(step));
        } else {
          onDone?.();
        }
      };
      rafIds.add(requestAnimationFrame(step));
    };

    const lines = collectLines(root);

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const el = entry.target as HTMLElement;
          if (revealed.has(el)) continue;
          revealed.add(el);
          revealLine(el, false);
        }
      },
      {
        root: null,
        rootMargin: VIEWPORT_ROOT_MARGIN,
        threshold: 0,
      }
    );

    // Register observers time-sliced so a huge artifact never blocks a frame.
    chunked(lines, (el) => observer.observe(el));

    // Hard fallback: reveal anything that never crossed the viewport, then
    // force-visible every .rw so nothing can remain at opacity 0.
    const fallbackId = window.setTimeout(() => {
      const remaining = collectLines(root).filter((el) => !revealed.has(el));
      chunked(
        remaining,
        (el) => {
          if (revealed.has(el)) return;
          revealed.add(el);
          revealLine(el, true);
        },
        () => {
          const spans = Array.from(root.querySelectorAll<HTMLSpanElement>(".rw"));
          chunked(spans, (span) => {
            span.style.transition = "none";
            span.style.opacity = "1";
          });
        }
      );
    }, FALLBACK_MS);

    return () => {
      observer.disconnect();
      window.clearTimeout(fallbackId);
      rafIds.forEach((id) => cancelAnimationFrame(id));
      rafIds.clear();
    };
  }, [artifacts]);

  return (
    <div ref={rootRef}>
      <ArtifactRenderer artifacts={artifacts} />
    </div>
  );
}

export default memo(RevealArtifactRenderer);