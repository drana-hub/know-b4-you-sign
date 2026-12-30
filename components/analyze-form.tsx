"use client";

import { Loader2, Sparkles } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { DOCUMENT_TYPES, IS_PUBLIC_DEMO } from "@/lib/doc-types";
import { SAMPLES } from "@/lib/samples";
import { cn } from "@/lib/utils";

// Mirror of the server-side bounds in app/api/analyze/route.ts. Client-side they
// only gate the button + messaging for a snappy UX; the server is the real
// validator (never trust the client).
const MIN_CHARS = 50;
const MAX_CHARS = IS_PUBLIC_DEMO ? 12_000 : 50_000;

/**
 * Controlled form. State lives in the page (the orchestrator), so this stays a
 * pure presentational component: textarea + document-type select + Analyze
 * button, plus a live character count and the same min/max guidance the server
 * enforces.
 */
export function AnalyzeForm({
  documentText,
  documentType,
  isLoading,
  onTextChange,
  onTypeChange,
  onSubmit,
}: {
  documentText: string;
  documentType: string;
  isLoading: boolean;
  onTextChange: (value: string) => void;
  onTypeChange: (value: string) => void;
  onSubmit: () => void;
}) {
  const length = documentText.trim().length;
  const tooShort = length > 0 && length < MIN_CHARS;
  const tooLong = length > MAX_CHARS;
  const canSubmit = !isLoading && length >= MIN_CHARS && !tooLong;

  return (
    <Card>
      <CardContent className="space-y-4 pt-6">
        <div className="space-y-1.5">
          <label htmlFor="document-text" className="block text-sm font-medium text-stone-700">
            Paste the document
          </label>
          <div className="flex flex-wrap items-center gap-2 pb-1 text-sm text-stone-600">
            Or try a sample:
            {SAMPLES.map((s) => (
              <Button
                key={s.label}
                type="button"
                variant="secondary"
                disabled={isLoading}
                onClick={() => {
                  onTextChange(s.text);
                  onTypeChange(s.type);
                }}
              >
                {s.label}
              </Button>
            ))}
          </div>
          <Textarea
            id="document-text"
            value={documentText}
            onChange={(e) => onTextChange(e.target.value)}
            disabled={isLoading}
            rows={12}
            placeholder="Paste the full text of the lease, offer, policy, loan, or terms you're about to sign…"
          />
          <div className="flex items-center justify-between text-xs">
            <span
              className={cn(
                "text-stone-500",
                (tooShort || tooLong) && "text-amber-600",
              )}
            >
              {tooShort
                ? `At least ${MIN_CHARS} characters needed`
                : tooLong
                  ? `Over the ${MAX_CHARS.toLocaleString()} character limit`
                  : IS_PUBLIC_DEMO
                    ? "Remove names and private details first. Your text goes to Cloudflare and Anthropic for this analysis. We do not save it."
                    : "Your text goes to Cloudflare and Anthropic, and is saved in your database."}
            </span>
            <span className="shrink-0 pl-4 tabular-nums text-stone-500">
              {length.toLocaleString()} chars
            </span>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-[1fr_auto] sm:items-end">
          <div className="space-y-1.5">
            <label htmlFor="document-type" className="block text-sm font-medium text-stone-700">
              Document type
            </label>
            <Select
              id="document-type"
              value={documentType}
              onChange={(e) => onTypeChange(e.target.value)}
              disabled={isLoading}
            >
              {DOCUMENT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </Select>
          </div>

          <Button size="lg" onClick={onSubmit} disabled={!canSubmit} className="w-full sm:w-auto">
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                Analyzing…
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" aria-hidden />
                Analyze
              </>
            )}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
