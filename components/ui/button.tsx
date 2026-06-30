import * as React from "react";
import { cn } from "@/lib/utils";

type Variant = "primary" | "secondary" | "ghost";
type Size = "default" | "lg";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
}

const variantClasses: Record<Variant, string> = {
  primary:
    "bg-stone-900 text-stone-50 hover:bg-stone-800 focus-visible:ring-stone-900",
  secondary:
    "border border-stone-300 bg-white text-stone-900 hover:bg-stone-100 focus-visible:ring-stone-400",
  ghost: "text-stone-600 hover:bg-stone-100 hover:text-stone-900 focus-visible:ring-stone-400",
};

const sizeClasses: Record<Size, string> = {
  default: "h-10 px-4 text-sm",
  lg: "h-12 px-6 text-base",
};

/**
 * A small, dependency-free button in the shadcn idiom: a `cn`-merged className
 * so callers can override, sensible focus-visible rings for accessibility, and
 * a disabled state. forwardRef so it composes with anything that needs the node.
 */
export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "default", ...props }, ref) => (
    <button
      ref={ref}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-offset-stone-50",
        "disabled:pointer-events-none disabled:opacity-50",
        variantClasses[variant],
        sizeClasses[size],
        className,
      )}
      {...props}
    />
  ),
);
Button.displayName = "Button";
