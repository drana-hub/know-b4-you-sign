"use client";

import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { AnalyzeForm } from "@/components/analyze-form";
import { ResultsView } from "@/components/results-view";
import { EmptyState, LoadingState, ErrorState } from "@/components/states";
import { History } from "@/components/history";
import { DOCUMENT_TYPES, IS_PUBLIC_DEMO } from "@/lib/doc-types";
import type { EnrichedAnalysisResult } from "@/lib/schema";

type Status = "idle" | "loading" | "success" | "error";

/**
 * The single page. It's a small state machine — idle | loading | success |
 * error — driving which view renders. All the LLM work happens server-side via
 * POST /api/analyze; this component never sees the API key, only the result.
 *
 * Key product constraint honored here: the API is only ever called on an
 * explicit Analyze click, never on keystroke.
 */
export default function Home() {
  const [documentText, setDocumentText] = useState("");
  const [documentType, setDocumentType] = useState<string>(DOCUMENT_TYPES[0].value);
  const [status, setStatus] = useState<Status>("idle");
  const [result, setResult] = useState<EnrichedAnalysisResult | null>(null);
  const [error, setError] = useState<string>("");
  // Bumped after each successful analysis so the history list refetches and
  // shows the new entry without a page reload.
  const [historyKey, setHistoryKey] = useState(0);

  async function handleAnalyze() {
    setStatus("loading");
    setError("");
    setResult(null);

    try {
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ documentText, documentType }),
      });

      const data = await res.json();

      if (!res.ok) {
        // The route returns { error: "<safe message>" } on every failure path.
        setError(data?.error ?? "Something went wrong. Please try again.");
        setStatus("error");
        return;
      }

      setResult(data as EnrichedAnalysisResult);
      setStatus("success");
      setHistoryKey((k) => k + 1); // refresh history with the just-saved analysis
    } catch {
      setError("We couldn't complete the request. Check your connection and try again.");
      setStatus("error");
    }
  }

  // Load a previously stored analysis (clicked from the history list) and show
  // it in the same results view as a fresh one.
  async function loadPast(id: string) {
    setStatus("loading");
    setError("");
    setResult(null);

    try {
      const res = await fetch(`/api/analyses/${id}`, { cache: "no-store" });
      const data = await res.json();
      if (!res.ok) {
        setError(data?.error ?? "Couldn't load that analysis.");
        setStatus("error");
        return;
      }
      setResult(data as EnrichedAnalysisResult);
      setStatus("success");
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch {
      setError("We couldn't load that analysis. Please try again.");
      setStatus("error");
    }
  }

  return (
    <main className="mx-auto min-h-screen w-full max-w-3xl px-4 py-10 sm:py-16">
      {/* Header */}
      <header className="mb-8 space-y-3">
        <div className="inline-flex items-center gap-2 rounded-full border border-stone-200 bg-white px-3 py-1 text-xs font-medium text-stone-500">
          <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" aria-hidden />
          Comprehension aid · not legal advice
        </div>
        <h1 className="text-2xl font-semibold tracking-tight text-stone-900 sm:text-3xl">
          Know what you&apos;re signing before you sign it
        </h1>
        <p className="max-w-xl text-sm leading-relaxed text-stone-600">
          Paste a lease, job offer, loan, insurance policy, or terms of service. You&apos;ll
          get a plain-English summary and the clauses worth a closer look — each with the
          exact wording from your document and a question you could ask.
        </p>
      </header>

      {/* Input */}
      <AnalyzeForm
        documentText={documentText}
        documentType={documentType}
        isLoading={status === "loading"}
        onTextChange={setDocumentText}
        onTypeChange={setDocumentType}
        onSubmit={handleAnalyze}
      />

      {/* Output state machine */}
      <section className="mt-6">
        {status === "idle" && <EmptyState />}
        {status === "loading" && <LoadingState />}
        {status === "error" && <ErrorState message={error} onRetry={handleAnalyze} />}
        {status === "success" && result && <ResultsView result={result} />}
      </section>

      {/* Persisted history — the visible payoff of the Phase 1 database. */}
      {!IS_PUBLIC_DEMO && (
        <section className="mt-6">
          <History refreshSignal={historyKey} onSelect={loadPast} />
        </section>
      )}

      <footer className="mt-12 border-t border-stone-200 pt-6 text-center text-xs text-stone-500">
        This tool explains documents. It does not give legal advice or tell you whether to sign.{" "}
        <a className="underline" href="https://www.mindful-engineer.in/projects/know-b4-you-sign">
          See how it works
        </a>
      </footer>
    </main>
  );
}
