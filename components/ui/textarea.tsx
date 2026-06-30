import * as React from "react";
import { cn } from "@/lib/utils";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "w-full rounded-lg border border-stone-300 bg-white p-3 text-sm text-stone-900",
      "placeholder:text-stone-400 shadow-sm transition-colors resize-y",
      "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-stone-400 focus-visible:border-stone-400",
      "disabled:cursor-not-allowed disabled:opacity-60",
      className,
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";
