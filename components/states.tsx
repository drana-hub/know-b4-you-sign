import { FileSearch, AlertTriangle, ShieldCheck } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

/**
 * The three non-result states. Keeping them as named, presentational components
 * (no data fetching here) means page.tsx reads as a clean state machine:
 * idle -> loading -> (success | error).
 */

/** Shown before the first analysis — explains what to do, sets the tone. */
export function EmptyState() {
  return (
    <Card className="border-dashed">
      <CardContent className="flex flex-col items-center gap-3 py-14 text-center">
        <div className="rounded-full bg-stone-100 p-3">
          <ShieldCheck className="h-6 w-6 text-stone-500" aria-hidden />
        </div>
        <p className="max-w-sm text-sm text-stone-500">
          Paste a document, pick its type, and press{" "}
          <span className="font-medium text-stone-700">Analyze</span>. You&apos;ll get
          a plain-English summary and the clauses worth a closer look.
        </p>
      </CardContent>
    </Card>
  );
}

/** Shown while the request is in flight — skeletons that mirror the result layout. */
export function LoadingState() {
  return (
    <div className="space-y-4" aria-busy="true" aria-live="polite">
      <Card>
        <CardContent className="space-y-3 pt-6">
          <div className="flex items-center gap-2 text-sm text-stone-500">
            <FileSearch className="h-4 w-4 animate-pulse" aria-hidden />
            Reading the document and checking each clause…
          </div>
          <Skeleton className="h-4 w-full" />
          <Skeleton className="h-4 w-11/12" />
          <Skeleton className="h-4 w-4/5" />
        </CardContent>
      </Card>
      {[0, 1, 2].map((i) => (
        <Card key={i}>
          <CardContent className="space-y-3 pt-6">
            <Skeleton className="h-5 w-1/3" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-2/3" />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}

/** Shown when the request failed — a safe message and a retry. */
export function ErrorState({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <Card className="border-red-200">
      <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
        <div className="rounded-full bg-red-50 p-3">
          <AlertTriangle className="h-6 w-6 text-red-500" aria-hidden />
        </div>
        <p className="max-w-sm text-sm text-stone-600">{message}</p>
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      </CardContent>
    </Card>
  );
}
