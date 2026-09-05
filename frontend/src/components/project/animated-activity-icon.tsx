"use client";

import { defineElement } from "@lordicon/element";
import type { DetailedHTMLProps, HTMLAttributes } from "react";
import type { ActivityIcon } from "@/lib/api/stream-types";

// Official Lordicon custom element (`<lord-icon>`). Register it once, on the
// client only — during SSR/prerender the registry does not exist.
if (typeof window !== "undefined") {
  defineElement();
}

declare module "react" {
  // Ambient JSX augmentation for the documented <lord-icon> custom element.
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace JSX {
    interface IntrinsicElements {
      "lord-icon": DetailedHTMLProps<
        HTMLAttributes<HTMLElement>,
        HTMLElement
      > & {
        src?: string;
        trigger?: string;
        delay?: string;
        colors?: string;
        stroke?: "light" | "regular" | "bold" | "1" | "2" | "3";
      };
    }
  }
}

// Local Lordicon Lottie assets (free wired/outline set), referenced by static
// public URL so the browser caches each file once and it never inflates the JS
// bundle. The backend stays completely unaware of icons: the activity event
// still only carries the canonical `category` slug, and this module maps it
// (via stream-types) to an asset.
const LORDICON_SRC: Record<ActivityIcon, string> = {
  brain: "/lordicon/brain.json",
  target: "/lordicon/target.json",
  magnifier: "/lordicon/magnifier.json",
  document: "/lordicon/document.json",
  compare: "/lordicon/compare.json",
  network: "/lordicon/network.json",
  filter: "/lordicon/filter.json",
  compass: "/lordicon/compass.json",
  cubes: "/lordicon/cubes.json",
  organization: "/lordicon/organization.json",
  checklist: "/lordicon/checklist.json",
  cog: "/lordicon/cog.json",
  check: "/lordicon/check.json",
  warning: "/lordicon/warning.json",
};

// Icons that represent a finished state: play once when the icon scrolls into
// view (`in` trigger), then rest on the last frame — never a distraction.
const TERMINAL_ICONS: ReadonlySet<ActivityIcon> = new Set<ActivityIcon>([
  "check",
  "warning",
]);

// Force every painted role in the asset to black on a transparent background.
// All assets only use these three roles, so the icon is fully monochrome.
const MONO_COLORS = "primary:#000000,secondary:#000000,tertiary:#000000";

// Official element attribute that scales the stroke weight of stroke-based
// layers ("regular" = medium) — documented values light/regular/bold. Only
// affects outlined shapes; filled layers are untouched.
const STROKE_WEIGHT: "light" | "regular" | "bold" = "regular";

// Pause length between animation cycles for active icons.
const CYCLE_PAUSE_MS = "1000";

type AnimatedActivityIconProps = {
  type: ActivityIcon;
  className?: string;
};

/**
 * Renders the Lordicon animation for an activity category via the official
 * `<lord-icon>` custom element, as a small inline status indicator.
 *
 * - Active categories: `trigger="loop"` with a documented `delay` between
 *   cycles — the icon plays through, pauses ~1s, then repeats.
 * - Terminal categories (completed/failed): `trigger="in"` — plays once when
 *   it enters the viewport and then rests.
 * - Monochrome via the documented `colors` attribute: black only.
 * - Sized to a fixed 20px box (inline + scoped CSS), so it never dictates the
 *   activity row height and the message always stays fully visible.
 */
export default function AnimatedActivityIcon({
  type,
  className = "",
}: AnimatedActivityIconProps) {
  const isTerminal = TERMINAL_ICONS.has(type);

  return (
    <lord-icon
      src={LORDICON_SRC[type]}
      trigger={isTerminal ? "in" : "loop"}
      delay={isTerminal ? undefined : CYCLE_PAUSE_MS}
      colors={MONO_COLORS}
      stroke={STROKE_WEIGHT}
      className={`activity-lordicon pointer-events-none ${className}`}
      style={{ width: 20, height: 20 }}
    />
  );
}