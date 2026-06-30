"use client";

import { useCallback, useEffect, useState } from "react";
import { Clock, ChevronRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { labelForDocType } from "@/lib/doc-types";
import type { AnalysisSummary } from "@/lib/schema";

/**
 * "Recent analyses" — the visible payoff of adding Postgres. Fetches the stored
 * history from /api/analyses and lets you click one to reload it.
 *
 * `refreshSignal` is a counter the page bumps after each new analysis; changing
 * it re-runs the fetch so a just-saved item shows up without a page reload.
 */
export function History({
  refreshSignal,
  onSelect,
}: {
  refreshSignal: number;
  onSelect: (id: string) => void;
}) {
  const [items, setItems] = useState<AnalysisSummary[]>([]);
  const [loaded, setLoaded] = useState(false);

  const load = useCallback(async () => {
    try {
      const res = await fetch("/api/analyses", { cache: "no-store" });
      if (!res.ok) return;
      const data = (await res.json()) as AnalysisSummary[];
      setItems(data);
    } catch {
      // History is non-critical; stay silent if the service is down.
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load, refreshSignal]);

  // Nothing stored yet (and nothing loading-worth-showing) → render nothing.
  if (loaded && items.length === 0) return null;

  return (
    <Card>
      <CardHeader className="flex flex-row items-center gap-2 pb-2">
        <Clock className="h-4 w-4 text-stone-400" aria-hidden />
        <CardTitle>Recent analyses</CardTitle>
      </CardHeader>
      <CardContent className="pt-0">
        <ul className="divide-y divide-stone-100">
          {items.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => onSelect(item.id)}
                className="flex w-full items-center justify-between gap-3 py-3 text-left transition-colors hover:bg-stone-50"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-stone-800">
                    {labelForDocType(item.documentType)}
                  </p>
                  <p className="text-xs text-stone-400">
                    {formatDate(item.createdAt)} ·{" "}
                    {item.flagCount} flag{item.flagCount === 1 ? "" : "s"}
                    {item.redCount > 0 ? ` · ${item.redCount} high` : ""}
                  </p>
                </div>
                <ChevronRight className="h-4 w-4 shrink-0 text-stone-300" aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
