"use client";

import { useState } from "react";
import { ChevronDown, Quote, HelpCircle, BadgeCheck, TriangleAlert, BookOpen } from "lucide-react";
import { Card } from "@/components/ui/card";
import { SeverityBadge, severityBorder } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { VerifiedFlaggedClause } from "@/lib/schema";

/**
 * One flagged clause. Collapsed, it shows enough to triage (severity, title,
 * plain-English meaning). Expanded, it reveals the *why*, the verbatim snippet
 * shown as a distinct quoted block, and the suggested question.
 *
 * Client component because it owns the expand/collapse state — the only
 * interactivity on the results screen.
 */
export function FlagCard({ clause }: { clause: VerifiedFlaggedClause }) {
  const [open, setOpen] = useState(clause.severity === "red");

  return (
    <Card className={cn("border-l-4", severityBorder[clause.severity])}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="flex w-full items-start justify-between gap-4 p-5 text-left sm:p-6"
      >
        <div className="space-y-2">
          <SeverityBadge severity={clause.severity} />
          <h3 className="text-base font-semibold leading-snug text-stone-900">
            {clause.title}
          </h3>
          <p className="text-sm leading-relaxed text-stone-600">{clause.plainEnglish}</p>
        </div>
        <ChevronDown
          className={cn(
            "mt-1 h-5 w-5 shrink-0 text-stone-400 transition-transform",
            open && "rotate-180",
          )}
          aria-hidden
        />
      </button>

      {open && (
        <div className="space-y-5 px-5 pb-6 sm:px-6">
          <Detail label="Why it's flagged">
            <p className="text-sm leading-relaxed text-stone-700">{clause.whyFlagged}</p>
          </Detail>

          <Detail label="From your document" icon={<Quote className="h-3.5 w-3.5" />}>
            {/* The verbatim citation, visually set apart so the reader can match
                it against their own copy. */}
            <blockquote className="border-l-2 border-stone-300 bg-stone-50 px-4 py-3 text-sm italic leading-relaxed text-stone-700">
              &ldquo;{clause.originalSnippet}&rdquo;
            </blockquote>
            <SnippetVerification verified={clause.snippetVerified} />
          </Detail>

          <Detail label="A question you could ask" icon={<HelpCircle className="h-3.5 w-3.5" />}>
            <p className="text-sm leading-relaxed text-stone-700">{clause.suggestedQuestion}</p>
          </Detail>

          {/* Phase 2 (RAG): the knowledge-base entries that grounded this flag.
              Only shown when retrieval actually cited something. */}
          {clause.references.length > 0 && (
            <Detail label="Grounded by" icon={<BookOpen className="h-3.5 w-3.5" />}>
              <ul className="space-y-1">
                {clause.references.map((ref) => (
                  <li key={ref.key} className="text-sm leading-relaxed text-stone-700">
                    {ref.source}
                  </li>
                ))}
              </ul>
            </Detail>
          )}
        </div>
      )}
    </Card>
  );
}

function Detail({
  label,
  icon,
  children,
}: {
  label: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-stone-400">
        {icon}
        {label}
      </div>
      {children}
    </div>
  );
}

/**
 * Surfaces our server-side grounding check: did the quoted snippet actually
 * appear verbatim in the user's input? This is honesty about the model's
 * citation, not decoration.
 */
function SnippetVerification({ verified }: { verified: boolean }) {
  if (verified) {
    return (
      <p className="flex items-center gap-1.5 text-xs text-emerald-600">
        <BadgeCheck className="h-3.5 w-3.5" aria-hidden />
        Found verbatim in your document.
      </p>
    );
  }
  return (
    <p className="flex items-center gap-1.5 text-xs text-amber-600">
      <TriangleAlert className="h-3.5 w-3.5" aria-hidden />
      Couldn&apos;t match this quote exactly in your text — double-check it against your copy.
    </p>
  );
}
