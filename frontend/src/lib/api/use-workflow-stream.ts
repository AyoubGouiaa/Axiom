import { useEffect, useReducer, useRef } from "react";
import {
  type StreamEvent,
  type NodeStatus,
  type ActivityIcon,
  WORKFLOW_NODES,
  ACTIVITY_CATEGORY_ICON,
  isRunningRejection,
} from "./stream-types";
import { ApiError } from "./client";
import { getBrowserAccessToken } from "@/lib/supabase/browser";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type FeedItem = {
  id: string;
  node: string | null;
  agent: string | null;
  message: string;
  timestamp: string;
  eventType: string;
};

export type NodeState = {
  status: NodeStatus;
  progress: number; // 0-100
  startedAt: number | null;
  completedAt: number | null;
};

/**
 * Deterministic progress floor for each backend-reported activity stage.
 *
 * The backend announces progress through `agent.activity` events carrying a
 * `category` slug (e.g. "reviewing", "finalizing"). LLM-heavy agents emit few
 * tool/progress events, so without stage awareness their nodes would sit low
 * until a terminal event then jump to 100%. Applying `max(progress, floor)` on
 * every activity event makes the bar climb deterministically with narrative
 * depth without ever moving backwards. `working` is a heartbeat — floor 0.
 */
const STAGE_PROGRESS_FLOOR: Record<string, number> = {
  working: 0,
  understanding: 5,
  identifying: 15,
  searching: 25,
  exploring: 25,
  reviewing: 40,
  comparing: 55,
  synthesizing: 75,
  narrowing: 75,
  defining: 75,
  structuring: 80,
  finalizing: 90,
  completed: 90,
  failed: 90,
};

/**
 * Curated, backend-driven activity for a node. The backend decides what to
 * show (via `agent.activity` events); the frontend only stores the latest
 * event per node and maps its `category` slug to a display icon.
 */
export type NodeActivityState = {
  message: string;
  category: string;
  icon: ActivityIcon;
  isActive: boolean;
  isComplete: boolean;
};

export type StreamState = {
  streamStatus:
    | "connecting"
    | "streaming"
    | "completed"
    | "failed"
    | "rejected"
    | "cancelled";
  nodeStates: Record<string, NodeState>;
  feedItems: FeedItem[];
  activities: Record<string, NodeActivityState>;
};

type StreamAction =
  | { type: "STREAM_STATUS"; status: StreamState["streamStatus"] }
  | { type: "NEW_EVENT"; event: StreamEvent; id: string }
  | { type: "RESET" };

function getInitialState(): StreamState {
  const nodeStates: Record<string, NodeState> = {};
  for (const node of WORKFLOW_NODES) {
    nodeStates[node] = {
      status: "idle",
      progress: 0,
      startedAt: null,
      completedAt: null,
    };
  }
  return {
    streamStatus: "connecting",
    nodeStates,
    feedItems: [],
    activities: {},
  };
}

function streamReducer(state: StreamState, action: StreamAction): StreamState {
  if (action.type === "RESET") {
    return getInitialState();
  }

  if (action.type === "STREAM_STATUS") {
    return { ...state, streamStatus: action.status };
  }

  if (action.type === "NEW_EVENT") {
    const { event, id } = action;
    const { node, type } = event;

    // Build feed item
    // Only add to feed if it's an interesting progress/completion event (ignore pure queued/internal events)
    let newFeedItems = state.feedItems;
    const isFeedEvent =
      type.includes("progress") ||
      type.includes("completed") ||
      type.includes("started") ||
      type.includes("failed");

    // Don't add structural graph/execution events to feed unless it's a failure
    const isStructural = type.startsWith("graph.") || type.startsWith("execution.");
    
    if (isFeedEvent && (!isStructural || type.endsWith(".failed"))) {
      const feedItem: FeedItem = {
        id,
        node,
        agent: event.agent,
        message: event.message,
        timestamp: event.timestamp,
        eventType: event.type,
      };
      newFeedItems = [feedItem, ...state.feedItems].slice(0, 500); // newest at top, capped
    }

    let newState = { ...state, feedItems: newFeedItems };

    if (!node || !(WORKFLOW_NODES as readonly string[]).includes(node)) {
      return newState;
    }

    const prevNode = state.nodeStates[node];
    const newNode = { ...prevNode };

    const now = Date.now();

    switch (type) {
      case "node.queued":
        if (newNode.status === "idle") {
          newNode.status = "queued";
          newNode.progress = 5;
        }
        break;
      case "node.started":
        newNode.status = "active";
        newNode.progress = Math.max(newNode.progress, 15);
        if (!newNode.startedAt) newNode.startedAt = now;
        break;
      case "agent.started":
        if (newNode.status === "queued" || newNode.status === "idle") {
          newNode.status = "active";
          if (!newNode.startedAt) newNode.startedAt = now;
        }
        newNode.progress = Math.max(newNode.progress, 20);
        break;
      case "agent.activity": {
        // Backend-curated activity: display as-is (last-wins), never build a
        // feed entry. The node's progress is raised to the stage floor so the
        // bar reflects narrative depth even for tool-light agents. Only lights
        // the node up if idle.
        if (newNode.status === "idle" || newNode.status === "queued") {
          newNode.status = "active";
          if (!newNode.startedAt) newNode.startedAt = now;
        }
        const category = event.category ?? "working";
        const categoryFloor = STAGE_PROGRESS_FLOOR[category] ?? 0;
        if (categoryFloor > newNode.progress) {
          newNode.progress = categoryFloor;
        }
        const isTerminal = category === "completed" || category === "failed";
        newState = {
          ...newState,
          activities: {
            ...newState.activities,
            [node]: {
              message: event.message,
              category,
              icon: ACTIVITY_CATEGORY_ICON[category] ?? "thinking",
              isActive: !isTerminal,
              isComplete: isTerminal,
            },
          },
        };
        break;
      }
      case "tool.started":
        newNode.progress = Math.min(85, newNode.progress + 6);
        break;
      case "tool.completed":
        newNode.progress = Math.min(85, newNode.progress + 6);
        break;
      case "node.progress":
      case "agent.progress":
        newNode.progress = Math.min(85, newNode.progress + 4);
        break;
      case "agent.completed":
        newNode.progress = Math.min(90, newNode.progress + 5);
        break;
      case "node.completed":
        newNode.status = "completed";
        newNode.progress = 100;
        if (!newNode.completedAt) newNode.completedAt = now;
        break;
      case "node.failed":
      case "agent.failed":
        newNode.status = "failed";
        if (!newNode.completedAt) newNode.completedAt = now;
        break;
    }

    return {
      ...newState,
      nodeStates: {
        ...state.nodeStates,
        [node]: newNode,
      },
    };
  }

  return state;
}

export function useWorkflowStream(
  projectId: string,
  runId: string | null,
  accessToken: string | null
) {
  const [state, dispatch] = useReducer(streamReducer, null, getInitialState);
  
  // Ref to prevent race conditions when unmounting/remounting React Strict Mode
  const abortControllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!runId || !accessToken) return;

    dispatch({ type: "RESET" });

    const abortController = new AbortController();
    abortControllerRef.current = abortController;

    const url = `${API_BASE_URL}/api/v1/projects/${encodeURIComponent(
      projectId
    )}/workflow-runs/${encodeURIComponent(runId)}/stream`;

    let buffer = "";

    async function connect() {
      // Prefer a freshly-read session token over the one captured by the
      // caller earlier. Supabase can rotate the access token asynchronously,
      // so never open the stream with a token that may have gone stale.
      let token: string | null = accessToken;
      try {
        const fresh = await getBrowserAccessToken();
        if (fresh) {
          token = fresh;
        }
      } catch {
        // Fall back to the caller-provided token.
      }

      // Never open a stream with a missing or malformed token — a bare
      // `Bearer`/`Bearer null`/`Bearer <not-a-jwt>` must not reach the
      // backend. Without a valid token, fail cleanly on the client instead.
      if (
        !token ||
        !/^[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)
      ) {
        dispatch({ type: "STREAM_STATUS", status: "failed" });
        return;
      }

      try {
        const response = await fetch(url, {
          headers: {
            Authorization: `Bearer ${token}`,
            Accept: "text/event-stream",
          },
          signal: abortController.signal,
        });

        if (!response.ok) {
          throw new ApiError(response.status, `Stream failed: ${response.statusText}`);
        }

        if (!response.body) {
          throw new Error("No response body");
        }

        dispatch({ type: "STREAM_STATUS", status: "streaming" });

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");

        let eventIdCounter = 0;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          // sse_starlette uses CRLF (\r\n\r\n) as the event delimiter.
          // Match both CRLF and plain LF double-newlines for robustness.
          const lines = buffer.split(/\r?\n\r?\n/);
          buffer = lines.pop() ?? ""; // keep the last incomplete chunk in buffer

          for (const chunk of lines) {
            // Ignore ping comments: : ping
            if (chunk.startsWith(":")) continue;

            const dataMatch = chunk.match(/data:\s*(.+)/);
            if (!dataMatch) continue;

            // Strip trailing CR that may be captured by .+ in CRLF streams.
            const dataStr = dataMatch[1].replace(/\r$/, "");
            try {
              const event = JSON.parse(dataStr) as StreamEvent;

              // Check for RUNNING rejection
              if (isRunningRejection(event)) {
                dispatch({ type: "STREAM_STATUS", status: "rejected" });
                abortController.abort();
                return;
              }

              eventIdCounter++;
              dispatch({
                type: "NEW_EVENT",
                event,
                id: `${Date.now()}-${eventIdCounter}`,
              });

              if (
                event.type === "execution.completed" ||
                event.type === "graph.completed"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "completed" });
              } else if (
                event.type === "execution.cancelled" ||
                event.type === "graph.cancelled"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "cancelled" });
              } else if (
                event.type === "execution.failed" ||
                event.type === "graph.failed"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "failed" });
              }
            } catch (e) {
              console.error("Failed to parse SSE data", e);
            }
          }
        }

        // Flush remaining complete events left in the buffer after EOF.
        // The stream may end without a trailing delimiter, leaving one or
        // more complete SSE frames plus a possible incomplete fragment.
        if (buffer.trim()) {
          const remaining = buffer.split(/\r?\n\r?\n/);
          for (const chunk of remaining) {
            if (!chunk.trim() || chunk.startsWith(":")) continue;
            const dataMatch = chunk.match(/data:\s*(.+)/);
            if (!dataMatch) continue;
            const dataStr = dataMatch[1].replace(/\r$/, "");
            try {
              const event = JSON.parse(dataStr) as StreamEvent;
              if (isRunningRejection(event)) continue;
              eventIdCounter++;
              dispatch({
                type: "NEW_EVENT",
                event,
                id: `${Date.now()}-${eventIdCounter}`,
              });
              if (
                event.type === "execution.completed" ||
                event.type === "graph.completed"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "completed" });
              } else if (
                event.type === "execution.cancelled" ||
                event.type === "graph.cancelled"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "cancelled" });
              } else if (
                event.type === "execution.failed" ||
                event.type === "graph.failed"
              ) {
                dispatch({ type: "STREAM_STATUS", status: "failed" });
              }
            } catch {
              // Incomplete or malformed — safe to discard.
            }
          }
        }
      } catch (err: unknown) {
        if (err instanceof Error && err.name !== "AbortError") {
          console.error("Workflow stream error", err);
          dispatch({ type: "STREAM_STATUS", status: "failed" });
        }
      }
    }

    connect();

    return () => {
      abortController.abort();
    };
  }, [projectId, runId, accessToken]);

  return state;
}
