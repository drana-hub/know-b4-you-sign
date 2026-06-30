import { FileText, Info, Scale } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { FlagCard } from "@/components/flag-card";
import { SEVERITY_ORDER, type EnrichedAnalysisResult } from "@/lib/schema";

/**
 * The result screen. Pure presentation of a validated EnrichedAnalysisResult:
 * a summary, the severity-sorted flags, then the model's own caveats (overall
 * risk + confidence) and the not-legal-advice disclaimer.
 */
export function ResultsView({ result }: { result: EnrichedAnalysisResult }) {
  // Sort red -> amber -> green so the most attention-worthy items come first.
  const flags = [...result.flaggedClauses].sort(
    (a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity],
  );

  const counts = flags.reduce(
    (acc, f) => ({ ...acc, [f.severity]: (acc[f.severity] ?? 0) + 1 }),
    {} as Record<string, number>,
  );

  return (
    <div className="space-y-4">
      {/* Plain-English summary */}
      <Card>
        <CardHeader className="flex flex-row items-center gap-2 pb-2">
          <FileText className="h-4 w-4 text-stone-400" aria-hidden />
          <CardTitle>In plain English</CardTitle>
        </CardHeader>
        <CardContent className="pt-0">
          <p className="text-sm leading-relaxed text-stone-700">{result.summary}</p>
        </CardContent>
      </Card>

      {/* Flags */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 px-1">
          <h2 className="text-sm font-semibold text-stone-900">
            {flags.length === 0
              ? "No clauses flagged"
              : `${flags.length} clause${flags.length === 1 ? "" : "s"} worth a look`}
          </h2>
          {flags.length > 0 && (
            <p className="text-xs text-stone-500">
              {counts.red ? `${counts.red} high · ` : ""}
              {counts.amber ? `${counts.amber} worth a look · ` : ""}
              {counts.green ? `${counts.green} standard` : ""}
            </p>
          )}
        </div>

        {flags.length === 0 ? (
          <Card>
            <CardContent className="py-8 text-center text-sm text-stone-500">
              Nothing was flagged for closer attention. See the confidence note below
              for what could and couldn&apos;t be assessed.
            </CardContent>
          </Card>
        ) : (
          flags.map((clause) => <FlagCard key={clause.id} clause={clause} />)
        )}
      </section>

      {/* Model's own caveats */}
      <Card className="bg-stone-50/60">
        <CardContent className="space-y-4 pt-6">
          <Caveat icon={<Scale className="h-4 w-4" />} label="Overall read">
            {result.overallRiskNote}
          </Caveat>
          <Caveat icon={<Info className="h-4 w-4" />} label="Where this analysis is unsure">
            {result.confidenceNote}
          </Caveat>
        </CardContent>
      </Card>

      {/* Not-legal-advice disclaimer */}
      <p className="px-1 text-xs leading-relaxed text-stone-500">{result.disclaimer}</p>
    </div>
  );
}

function Caveat({
  icon,
  label,
  children,
}: {
  icon: React.ReactNode;
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex gap-3">
      <span className="mt-0.5 text-stone-400" aria-hidden>
        {icon}
      </span>
      <div className="space-y-1">
        <div className="text-xs font-medium uppercase tracking-wide text-stone-400">
          {label}
        </div>
        <p className="text-sm leading-relaxed text-stone-700">{children}</p>
      </div>
    </div>
  );
}
