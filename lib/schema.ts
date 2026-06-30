import { z } from "zod";

/**
 * THE SINGLE SOURCE OF TRUTH for the analysis result shape.
 *
 * We define the shape twice on purpose, and that duplication is deliberate
 * defense-in-depth:
 *
 *  1. `ANALYSIS_JSON_SCHEMA` is sent to Claude via `output_config.format`. It
 *     CONSTRAINS the model at the API boundary so the response is guaranteed to
 *     be JSON in roughly this shape.
 *  2. `analysisResultSchema` (Zod) VALIDATES the response at our app boundary
 *     after parsing. Even a constrained model can surprise us (a refusal, a
 *     truncated response, a future model change), and we never want to render
 *     unvalidated data. Zod is also what gives us the TypeScript type for free.
 *
 * Why not generate one from the other? For Phase 0 the shape is small and
 * hand-keeping both is clearer to read (and to explain) than pulling in a
 * zod-to-json-schema dependency. If the shape grows, that's the upgrade.
 */

export const SEVERITIES = ["red", "amber", "green"] as const;
export type Severity = (typeof SEVERITIES)[number];

// --- Zod schema (validation + type derivation) ------------------------------

export const flaggedClauseSchema = z.object({
  id: z.string(),
  title: z.string(),
  severity: z.enum(SEVERITIES),
  plainEnglish: z.string(),
  whyFlagged: z.string(),
  // The verbatim quote. This is our grounding/citation — it must be checkable
  // against the source, which is exactly what we verify server-side (below).
  originalSnippet: z.string(),
  suggestedQuestion: z.string(),
});

export const analysisResultSchema = z.object({
  documentType: z.string(),
  summary: z.string(),
  flaggedClauses: z.array(flaggedClauseSchema),
  overallRiskNote: z.string(),
  confidenceNote: z.string(),
  disclaimer: z.string(),
});

export type FlaggedClause = z.infer<typeof flaggedClauseSchema>;
export type AnalysisResult = z.infer<typeof analysisResultSchema>;

// --- Enriched result (what the API actually returns to the client) ----------

/**
 * A citation (Phase 2 / RAG): which knowledge-base entry grounded this flag.
 * `source` is the human label we show in the "Grounded by" section.
 */
export type Reference = { key: string; title: string; source: string };

/**
 * After validating the model's output we add `snippetVerified` (whether the
 * verbatim snippet really appears in the input) and `references` (the knowledge
 * entries that grounded the flag — Phase 2 RAG citations).
 */
export type VerifiedFlaggedClause = FlaggedClause & {
  snippetVerified: boolean;
  references: Reference[];
};

export type EnrichedAnalysisResult = Omit<AnalysisResult, "flaggedClauses"> & {
  flaggedClauses: VerifiedFlaggedClause[];
};

// --- JSON schema sent to the model ------------------------------------------

// Structured outputs require `additionalProperties: false` and every property
// listed in `required`. We deliberately avoid min/max/length constraints here —
// those aren't supported by structured outputs and belong in the Zod layer.
export const ANALYSIS_JSON_SCHEMA = {
  type: "object",
  properties: {
    documentType: { type: "string" },
    summary: { type: "string" },
    flaggedClauses: {
      type: "array",
      items: {
        type: "object",
        properties: {
          id: { type: "string" },
          title: { type: "string" },
          severity: { type: "string", enum: SEVERITIES },
          plainEnglish: { type: "string" },
          whyFlagged: { type: "string" },
          originalSnippet: { type: "string" },
          suggestedQuestion: { type: "string" },
        },
        required: [
          "id",
          "title",
          "severity",
          "plainEnglish",
          "whyFlagged",
          "originalSnippet",
          "suggestedQuestion",
        ],
        additionalProperties: false,
      },
    },
    overallRiskNote: { type: "string" },
    confidenceNote: { type: "string" },
    disclaimer: { type: "string" },
  },
  required: [
    "documentType",
    "summary",
    "flaggedClauses",
    "overallRiskNote",
    "confidenceNote",
    "disclaimer",
  ],
  additionalProperties: false,
} as const;

// --- Snippet verification ----------------------------------------------------

/**
 * Whitespace-tolerant verbatim check. PDFs and pasted text often differ from
 * the model's output only in spacing/newlines, so we collapse runs of
 * whitespace before comparing. We do NOT lowercase or strip punctuation —
 * "verbatim" should stay strict on the words themselves.
 */
export function verifySnippet(documentText: string, snippet: string): boolean {
  if (!snippet.trim()) return false;
  const normalize = (s: string) => s.replace(/\s+/g, " ").trim();
  return normalize(documentText).includes(normalize(snippet));
}

/** Severity sort order for rendering: red first, then amber, then green. */
export const SEVERITY_ORDER: Record<Severity, number> = {
  red: 0,
  amber: 1,
  green: 2,
};

/**
 * Lightweight row for the "recent analyses" history list (Phase 1). Mirrors the
 * service's AnalysisSummary; it's a plain type (not Zod-validated) because it's
 * read-only display data we control end to end.
 */
export type AnalysisSummary = {
  id: string;
  documentType: string;
  createdAt: string;
  flagCount: number;
  redCount: number;
};
