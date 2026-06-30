import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * `cn` merges conditional class names (clsx) and then resolves Tailwind
 * conflicts (tailwind-merge) so the last utility wins — e.g. cn("p-2", "p-4")
 * yields "p-4" instead of both. This is the one helper every shadcn-style
 * component leans on; it's why we can pass `className` overrides cleanly.
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
