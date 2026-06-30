import * as React from "react";
import { cn } from "@/lib/utils";
import type { Severity } from "@/lib/schema";

/**
 * Severity badge. A RESTRAINED palette per the brief: soft tinted background +
 * a saturated dot + readable text, used as an accent — not a loud full-width
 * alarm. The same three colors key the card's left border in flag-card.tsx.
 */
const severityStyles: Record<Severity, { wrap: string; dot: string; label: string }> = {
  red: {
    wrap: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
    dot: "bg-red-500",
    label: "High attention",
  },
  amber: {
    wrap: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
    dot: "bg-amber-500",
    label: "Worth a look",
  },
  green: {
    wrap: "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200",
    dot: "bg-emerald-500",
    label: "Standard",
  },
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  const s = severityStyles[severity];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
        s.wrap,
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", s.dot)} aria-hidden />
      {s.label}
    </span>
  );
}

/** The accent color used for a flag card's left border, per severity. */
export const severityBorder: Record<Severity, string> = {
  red: "border-l-red-400",
  amber: "border-l-amber-400",
  green: "border-l-emerald-400",
};
