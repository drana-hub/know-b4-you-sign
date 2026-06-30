import { cn } from "@/lib/utils";

/** A pulsing placeholder block used by the loading state. */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-md bg-stone-200", className)} />;
}
