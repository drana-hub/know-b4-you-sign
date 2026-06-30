import * as React from "react";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * A styled native <select>. We use the native element (not a Radix popover) on
 * purpose for Phase 0: it's accessible for free, works on mobile, and adds zero
 * dependencies. The chevron is a decorative overlay; the native control sits on
 * top, transparent, so it still owns all the interaction.
 */
export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <div className="relative">
    <select
      ref={ref}
      className={cn(
        "h-10 w-full appearance-none rounded-lg border border-stone-300 bg-white pl-3 pr-9 text-sm text-stone-900",
        "shadow-sm transition-colors",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-stone-400 focus-visible:border-stone-400",
        "disabled:cursor-not-allowed disabled:opacity-60",
        className,
      )}
      {...props}
    >
      {children}
    </select>
    <ChevronDown
      className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400"
      aria-hidden
    />
  </div>
));
Select.displayName = "Select";
