"use client";

import { useEffect, useRef } from "react";
import { motion } from "motion/react";
import type { FeedItem, NodeState } from "@/lib/api/use-workflow-stream";
import { AGENT_LABEL_MAP } from "@/lib/api/stream-types";

// ---------------------------------------------------------------------------
// WordReveal Component
// ---------------------------------------------------------------------------

function WordReveal({ text }: { text: string }) {
  const words = text.split(" ");

  const container = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: {
        staggerChildren: 0.03, // 30ms stagger between words
      },
    },
  };

  const item = {
    hidden: { opacity: 0 },
    show: { opacity: 1 },
  };

  return (
    <motion.span
      variants={container}
      initial="hidden"
      animate="show"
      className="inline-block"
    >
      {words.map((word, i) => (
        <motion.span key={i} variants={item} className="inline-block mr-[0.25em]">
          {word}
        </motion.span>
      ))}
    </motion.span>
  );
}

// ---------------------------------------------------------------------------
// ExecutionFeed Component
// ---------------------------------------------------------------------------

type ExecutionFeedProps = {
  feedItems: FeedItem[];
  nodeStates: Record<string, NodeState>;
};

export default function ExecutionFeed({ feedItems, nodeStates }: ExecutionFeedProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  
  // Keep scroll at bottom whenever feed changes
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [feedItems]);

  return (
    <div className="flex w-full flex-col overflow-hidden rounded-2xl border border-bg-muted bg-bg-warm/40">
      <div className="flex items-center justify-between border-b border-bg-muted bg-bg-warm/60 px-5 py-3">
        <div className="flex items-center gap-2">
          <svg className="h-4 w-4 text-text-tertiary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
          </svg>
          <span className="font-sans text-xs font-semibold uppercase tracking-wider text-text-secondary">
            Live Execution Feed
          </span>
        </div>
        <div className="font-sans text-[11px] font-medium text-text-tertiary">
          Show: All ▾
        </div>
      </div>

      <div 
        ref={scrollRef}
        className="feed-scroll flex h-64 flex-col gap-2 overflow-y-auto px-5 py-4"
      >
        {feedItems.length === 0 && (
          <div className="flex h-full items-center justify-center text-sm italic text-text-tertiary">
            Waiting for workflow to begin...
          </div>
        )}

        {/* Render in reverse because feedItems is newest-first, but we want newest at bottom */}
        {[...feedItems].reverse().map((item) => {
          // Determine agent color
          let dotClass = "bg-text-tertiary/40";
          
          if (item.node && nodeStates[item.node]) {
            const status = nodeStates[item.node].status;
            if (status === "active") dotClass = "bg-accent";
            else if (status === "completed") dotClass = "bg-success";
            else if (status === "failed") dotClass = "bg-error";
          }
          
          const label = item.agent || (item.node ? AGENT_LABEL_MAP[item.node] : "System");
          
          const date = new Date(item.timestamp);
          const timeString = `${date.getHours().toString().padStart(2, "0")}:${date.getMinutes().toString().padStart(2, "0")}:${date.getSeconds().toString().padStart(2, "0")}`;

          return (
            <div key={item.id} className="flex flex-col sm:flex-row sm:items-start gap-1 sm:gap-4 font-sans text-[13px] leading-relaxed">
              <div className="shrink-0 w-20 text-text-tertiary/70 font-medium">
                {timeString}
              </div>
              
              <div className="flex shrink-0 items-center gap-2 w-44">
                <div className={`h-2 w-2 rounded-full ${dotClass}`} />
                <span className="font-semibold text-text-secondary">
                  {label}
                </span>
              </div>
              
              <div className="flex-1 text-text-primary">
                <WordReveal text={item.message} />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
