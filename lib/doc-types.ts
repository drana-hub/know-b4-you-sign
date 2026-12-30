/**
 * The document types a user can pick. Kept as a typed const (not a free-text
 * field) so the value the UI sends matches what the prompt expects, and so the
 * <select> options and the server stay in sync from one source.
 *
 * `value` is what we send to the API and feed into the prompt; `label` is what
 * the user sees. The model is told to treat this as a strong hint about what
 * kind of agreement to expect.
 */
/** Set on the public website: nothing is saved and shorter texts are accepted. */
export const IS_PUBLIC_DEMO = process.env.NEXT_PUBLIC_DEMO === "true";

export const DOCUMENT_TYPES = [
  { value: "rental_lease", label: "Rental / Lease agreement" },
  { value: "job_offer", label: "Job offer / Employment contract" },
  { value: "insurance_policy", label: "Insurance policy" },
  { value: "loan_agreement", label: "Loan / Credit agreement" },
  { value: "terms_of_service", label: "Terms of Service / EULA" },
  { value: "other", label: "Other agreement" },
] as const;

export type DocumentTypeValue = (typeof DOCUMENT_TYPES)[number]["value"];

/** Human-readable label for a stored value (used when prompting the model). */
export function labelForDocType(value: string): string {
  return DOCUMENT_TYPES.find((t) => t.value === value)?.label ?? "Other agreement";
}
