"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import type { NodeState } from "@/lib/api/use-workflow-stream";
import { AGENT_LABEL_MAP, type ActivityIcon, type WorkflowNode } from "@/lib/api/stream-types";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatDuration(ms: number): string {
  const totalSeconds = Math.floor(Math.max(0, ms) / 1000);
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
}

// ---------------------------------------------------------------------------
// NodeTimer
// ---------------------------------------------------------------------------

function NodeTimer({
  startedAt,
  completedAt,
}: {
  startedAt: number | null;
  completedAt: number | null;
}) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!startedAt || completedAt) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [startedAt, completedAt]);

  if (!startedAt) return <span className="tabular-nums">--:--</span>;
  const elapsed = (completedAt || now) - startedAt;
  return <span className="tabular-nums">{formatDuration(elapsed)}</span>;
}

// ---------------------------------------------------------------------------
// Activity Icons (inline SVG — no external dependency)
// ---------------------------------------------------------------------------

type IconType = ActivityIcon;

function ActivityIcon({
  type,
  isComplete,
}: {
  type: IconType;
  isComplete: boolean;
}) {
  const base = isComplete
    ? "h-6 w-6 text-success"
    : "h-6 w-6 text-text-tertiary";

  switch (type) {
    case "search":
      return (
        <svg
          className={`${base} animate-[icon-search_2s_ease-in-out_infinite]`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <circle cx="11" cy="11" r="7" />
          <path strokeLinecap="round" d="M16 16l4.5 4.5" />
        </svg>
      );
    case "thinking":
      return (
        <svg
          className={`${base} animate-[icon-think_3s_ease-in-out_infinite]`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M9.663 17h4.674M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
          />
        </svg>
      );
    case "analyze":
      return (
        <svg
          className={base}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
          />
        </svg>
      );
    case "plan":
      return (
        <svg
          className={`${base} animate-[icon-think_3s_ease-in-out_infinite]`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
          />
        </svg>
      );
    case "design":
      return (
        <svg
          className={base}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
          />
        </svg>
      );
    case "check":
      return (
        <svg className="h-6 w-6 text-success" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      );
    case "fail":
      return (
        <svg className="h-6 w-6 text-error" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
        </svg>
      );
  }
}

// ---------------------------------------------------------------------------
// WordReveal — staggered word appearance
// ---------------------------------------------------------------------------

function WordReveal({ text, className = "" }: { text: string; className?: string }) {
  const words = text.split(" ");

  return (
    <AnimatePresence mode="wait">
      <motion.span
        key={text}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2 }}
        className={`inline ${className}`}
      >
        {words.map((word, i) => (
          <motion.span
            key={`${word}-${i}`}
            className="inline-block mr-[0.25em]"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{
              delay: i * 0.035,
              duration: 0.25,
              ease: "easeOut",
            }}
          >
            {word}
          </motion.span>
        ))}
      </motion.span>
    </AnimatePresence>
  );
}

// ---------------------------------------------------------------------------
// Edge — thin horizontal connector
// ---------------------------------------------------------------------------

type EdgeProps = {
  state: "idle" | "active" | "completed" | "failed";
  className?: string;
};

function Edge({ state, className = "" }: EdgeProps) {
  let borderClass = "border-bg-muted border-dashed";
  let showFlow = false;

  if (state === "completed") {
    borderClass = "border-success border-solid";
  } else if (state === "failed") {
    borderClass = "border-error border-solid";
  } else if (state === "active") {
    borderClass = "border-accent border-dashed";
    showFlow = true;
  }

  return (
    <div
      className={`relative flex items-center justify-center ${className}`}
      style={{ minWidth: 16, height: 2, width: 16 }}
    >
      <div className={`absolute w-full border-t-2 ${borderClass}`} />
      {showFlow && (
        <div className="absolute inset-0 overflow-hidden">
          <div
            className="h-full w-2 rounded-full bg-accent animate-[edge-flow_1.5s_linear_infinite]"
            style={{ "--edge-length": "16px" } as React.CSSProperties}
          />
        </div>
      )}
      <div
        className={`absolute right-0 -mr-0.5 h-2 w-2 rotate-45 border-r-2 border-t-2 ${borderClass} bg-transparent`}
      />
    </div>
  );
}

// ---------------------------------------------------------------------------
// DiagonalEdge — angled connector for fan-out / fan-in
// ---------------------------------------------------------------------------

function DiagonalEdge({
  state,
  direction,
}: {
  state: "idle" | "active" | "completed" | "failed";
  direction: "up" | "down";
}) {
  let borderClass = "border-bg-muted border-dashed";
  if (state === "completed") borderClass = "border-success border-solid";
  else if (state === "failed") borderClass = "border-error border-solid";
  else if (state === "active") borderClass = "border-accent border-dashed";

  const rotation = direction === "up" ? "-rotate-[30deg]" : "rotate-[30deg]";

  return (
    <div
      className={`flex items-center ${rotation}`}
      style={{ width: 22, height: 2 }}
    >
      <div className={`h-0 w-full border-t-2 ${borderClass}`} />
    </div>
  );
}

// ---------------------------------------------------------------------------
// AgentNode — large elastic information card with live activity
// ---------------------------------------------------------------------------

type NodeActivityState = {
  message: string;
  icon: IconType;
  isActive: boolean;
  isComplete: boolean;
};

type AgentNodeProps = {
  id: WorkflowNode;
  state: NodeState;
  isPolling?: boolean;
  activity?: NodeActivityState;
  width: number;
};

function AgentNode({ id, state, isPolling, activity, width }: AgentNodeProps) {
  const label = AGENT_LABEL_MAP[id];
  const { status, progress, startedAt, completedAt } = state;

  const effectiveProgress = isPolling ? 0 : progress;
  const isRunning = !isPolling && status === "active";
  const isDone = !isPolling && status === "completed";
  const isFailed = !isPolling && status === "failed";

  let cardClass = "border-bg-muted bg-bg-warm/30 text-text-tertiary/60";
  let barClass = "bg-bg-muted";

  if (isPolling) {
    cardClass = "border-accent/30 bg-bg-warm/50 text-text-tertiary animate-pulse";
    barClass = "bg-accent/30";
  } else if (status === "queued") {
    cardClass = "border-bg-muted bg-bg-warm/50 text-text-tertiary";
    barClass = "bg-bg-muted";
  } else if (isRunning) {
    cardClass =
      "border-accent bg-bg-warm text-text-primary shadow-[0_0_20px_rgba(34,28,18,0.06)]";
    barClass = "bg-accent";
  } else if (isDone) {
    cardClass = "border-success bg-success-soft/40 text-success";
    barClass = "bg-success";
  } else if (isFailed) {
    cardClass = "border-error bg-error-soft/30 text-error";
    barClass = "bg-error";
  }

  const showActivity = isRunning || (activity && !activity.isComplete);
  const showCompletion = isDone || isFailed;
  const activityText = showCompletion
    ? (activity?.message ?? (isDone ? "Complete" : "Failed"))
    : activity?.message;

  return (
    <div
      className={`relative flex flex-col overflow-hidden rounded-xl border transition-all duration-500 ${cardClass} ${
        isRunning ? "border-2 node-running-border" : ""
      }`}
      style={{ width, minHeight: 180 }}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-5 pt-4 pb-2.5">
        <span className="font-sans text-[14px] font-semibold leading-tight tracking-wide">
          {label}
        </span>
        <div className="flex h-6 w-6 shrink-0 items-center justify-center">
          {isRunning && !activity && (
            <div className="h-3 w-3 rounded-full bg-accent animate-[node-pulse_2s_infinite]" />
          )}
          {showCompletion && (
            <ActivityIcon type={isFailed ? "fail" : "check"} isComplete />
          )}
        </div>
      </div>

      {/* Activity area */}
      <div className="flex flex-1 items-start gap-3 px-5 py-3">
        {showActivity && activity && activityText && (
          <>
            <div className="mt-0.5 shrink-0">
              <ActivityIcon type={activity.icon} isComplete={false} />
            </div>
            <div className="min-w-0 flex-1">
              <span
                className={`block font-sans text-[15px] leading-snug text-text-secondary line-clamp-3 ${
                  isRunning ? "activity-shimmer" : ""
                }`}
              >
                <WordReveal text={activityText} />
              </span>
            </div>
          </>
        )}
        {showCompletion && activityText && (
          <div className="flex items-center gap-2.5">
            <ActivityIcon type={isFailed ? "fail" : "check"} isComplete />
            <span className="font-sans text-[15px] leading-snug text-success">
              {activityText}
            </span>
          </div>
        )}
      </div>

      {/* Footer: timer + progress */}
      <div className="flex items-center justify-between border-t border-bg-muted/40 px-5 py-3">
        <span className="font-sans text-[12px] font-medium uppercase tracking-wider opacity-70 tabular-nums">
          {!isPolling ? (
            <NodeTimer startedAt={startedAt} completedAt={completedAt} />
          ) : (
            <span>--:--</span>
          )}
        </span>
        <span className="font-sans text-[12px] font-semibold uppercase tracking-wider tabular-nums">
          {!isPolling && status !== "idle" ? `${Math.round(effectiveProgress)}%` : ""}
        </span>
      </div>

      {/* Progress bar */}
      <div className="h-[5px] w-full bg-bg-muted/30">
        <motion.div
          className={`h-full ${barClass}`}
          initial={{ width: 0 }}
          animate={{ width: isPolling ? "100%" : `${effectiveProgress}%` }}
          transition={{ duration: 0.6, ease: "easeInOut" }}
        />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// ExecutionGraph — full-width horizontal layout
// ---------------------------------------------------------------------------

const CARD_BASE_HEIGHT = 180;
const CARD_VERTICAL_GAP = 16;
const LINE_HEIGHT_PX = 22;

const NODE_COUNT = 5;
const MIN_NODE_WIDTH = 150;
const MAX_NODE_WIDTH = 264;
const FIXED_WIDTH = 220; // 2 end pills (60 each) + 2 fan connectors (26 each) + 3 edges (16 each)

type ExecutionGraphProps = {
  nodeStates: Record<string, NodeState>;
  isPolling?: boolean;
  activities?: Record<string, NodeActivityState>;
};

export default function ExecutionGraph({
  nodeStates,
  isPolling = false,
  activities = {},
}: ExecutionGraphProps) {
  const wrapperRef = useRef<HTMLDivElement>(null);
  const rowRef = useRef<HTMLDivElement>(null);
  const [availWidth, setAvailWidth] = useState(0);
  const [naturalHeight, setNaturalHeight] = useState(0);

  useEffect(() => {
    const wrapper = wrapperRef.current;
    const row = rowRef.current;
    if (!wrapper || !row) return;
    const measure = () => {
      setAvailWidth(wrapper.clientWidth);
      setNaturalHeight(row.offsetHeight);
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(wrapper);
    ro.observe(row);
    return () => ro.disconnect();
  }, []);

  // Distribute the available width across the five nodes. Cards stay as large
  // as possible; only on genuinely narrow viewports do we shrink to a readable
  // minimum, and if even that cannot fit we scale the whole row down uniformly
  // (never a horizontal scroll).
  const { nodeWidth, scale } = useMemo(() => {
    if (!availWidth) return { nodeWidth: MAX_NODE_WIDTH, scale: 1 };
    const ideal = Math.floor((availWidth - FIXED_WIDTH) / NODE_COUNT);
    const nodeWidth = Math.min(MAX_NODE_WIDTH, Math.max(MIN_NODE_WIDTH, ideal));
    const total = FIXED_WIDTH + NODE_COUNT * nodeWidth;
    return { nodeWidth, scale: total > availWidth ? availWidth / total : 1 };
  }, [availWidth]);

  const scaledHeight = useMemo(() => {
    if (!naturalHeight || scale >= 1) return undefined;
    return Math.round(naturalHeight * scale);
  }, [naturalHeight, scale]);

  const getEdgeState = (
    source: WorkflowNode,
    target: WorkflowNode | "END"
  ) => {
    if (isPolling) return "active";
    const sourceNode = nodeStates[source];
    if (!sourceNode) return "idle";
    if (sourceNode.status === "failed") return "failed";
    if (target === "END") {
      return sourceNode.status === "completed" ? "completed" : "idle";
    }
    const targetNode = nodeStates[target];
    if (!targetNode) return "idle";
    if (targetNode.status === "completed") return "completed";
    if (targetNode.status === "active") return "completed";
    if (sourceNode.status === "completed" && targetNode.status === "idle")
      return "active";
    return "idle";
  };

  const getStartEdgeState = (target: "knowledge_node" | "dataset_node") => {
    if (isPolling) return "active";
    const targetNode = nodeStates[target];
    if (!targetNode) return "idle";
    if (targetNode.status === "completed") return "completed";
    if (targetNode.status === "active") return "active";
    if (targetNode.status === "failed") return "failed";
    return "idle";
  };

  // Compute the fan-out/fan-in height based on the tallest parallel node.
  // Both Knowledge and Dataset cards are elastic (min 180px, up to 3 snapped
  // activity lines); the diagonal connectors must span the full stack which is
  // two card heights plus the vertical gap, plus each card's line growth. The
  // characters-per-line estimate tracks the responsive node width so the fan
  // stays proportional as cards grow/shrink.
  const charsPerLine = Math.max(12, Math.round((nodeWidth - 80) / 8));
  const parallelHeight = useMemo(() => {
    const linesFor = (msg: string | undefined): number => {
      if (!msg) return 0;
      return Math.min(3, Math.max(1, Math.ceil(msg.length / charsPerLine)));
    };
    const maxLines = Math.max(
      linesFor(activities.knowledge_node?.message),
      linesFor(activities.dataset_node?.message)
    );
    return (
      2 * CARD_BASE_HEIGHT + CARD_VERTICAL_GAP + 2 * maxLines * LINE_HEIGHT_PX
    );
  }, [activities, charsPerLine]);;

  return (
    <div ref={wrapperRef} className="w-full py-6">
      <div
        ref={rowRef}
        style={{
          height: scaledHeight,
          ...(scale < 1
            ? { transform: `scale(${scale})`, transformOrigin: "center top" }
            : {}),
        }}
        className="mx-auto flex w-fit items-center"
      >
        {/* START */}
        <div className="flex h-9 w-[60px] shrink-0 items-center justify-center rounded-full border border-bg-muted bg-bg-warm font-sans text-[11px] font-semibold tracking-widest text-text-tertiary">
          START
        </div>

        {/* Fan-out: START → [Knowledge, Dataset] */}
        <div
          className="relative mx-0.5 flex shrink-0 flex-col justify-center"
          style={{ height: parallelHeight }}
        >
          <div className="flex h-1/2 items-end">
            <DiagonalEdge state={getStartEdgeState("knowledge_node")} direction="up" />
          </div>
          <div className="flex h-1/2 items-start">
            <DiagonalEdge state={getStartEdgeState("dataset_node")} direction="down" />
          </div>
        </div>

        {/* Knowledge + Dataset (parallel) */}
        <div className="flex shrink-0 flex-col gap-4">
          <AgentNode
            id="knowledge_node"
            state={nodeStates.knowledge_node}
            isPolling={isPolling}
            activity={activities.knowledge_node}
            width={nodeWidth}
          />
          <AgentNode
            id="dataset_node"
            state={nodeStates.dataset_node}
            isPolling={isPolling}
            activity={activities.dataset_node}
            width={nodeWidth}
          />
        </div>

        {/* Fan-in: [Knowledge, Dataset] → Architecture */}
        <div
          className="relative mx-0.5 flex shrink-0 flex-col justify-center"
          style={{ height: parallelHeight }}
        >
          <div className="flex h-1/2 items-end">
            <DiagonalEdge
              state={getEdgeState("knowledge_node", "architecture_node")}
              direction="down"
            />
          </div>
          <div className="flex h-1/2 items-start">
            <DiagonalEdge
              state={getEdgeState("dataset_node", "architecture_node")}
              direction="up"
            />
          </div>
        </div>

        {/* Architecture */}
        <AgentNode
          id="architecture_node"
          state={nodeStates.architecture_node}
          isPolling={isPolling}
          activity={activities.architecture_node}
          width={nodeWidth}
        />

        <Edge state={getEdgeState("architecture_node", "roadmap_node")} />

        {/* Roadmap */}
        <AgentNode
          id="roadmap_node"
          state={nodeStates.roadmap_node}
          isPolling={isPolling}
          activity={activities.roadmap_node}
          width={nodeWidth}
        />

        <Edge state={getEdgeState("roadmap_node", "system_design_node")} />

        {/* System Design */}
        <AgentNode
          id="system_design_node"
          state={nodeStates.system_design_node}
          isPolling={isPolling}
          activity={activities.system_design_node}
          width={nodeWidth}
        />

        <Edge state={getEdgeState("system_design_node", "END")} />

        {/* END */}
        <div className="flex h-9 w-[60px] shrink-0 items-center justify-center rounded-full border border-bg-muted bg-bg-warm font-sans text-[11px] font-semibold tracking-widest text-text-tertiary">
          END
        </div>
      </div>
    </div>
  );
}
