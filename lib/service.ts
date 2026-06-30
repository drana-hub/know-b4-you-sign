import "server-only";

/**
 * Shared config + helpers for the Next routes that proxy to the Python service.
 * `server-only` keeps this (and the service URL) out of the client bundle.
 */

// Where the FastAPI service lives. Defaults to local dev; override with
// FASTAPI_URL in the environment (e.g. when deployed). No NEXT_PUBLIC_ prefix —
// the browser never talks to the service directly, only to our /api/* routes.
export const SERVICE_URL = process.env.FASTAPI_URL ?? "http://localhost:8000";

/**
 * FastAPI reports errors two ways:
 *   - HTTPException → { detail: "a message" }
 *   - 422 validation → { detail: [{ loc, msg, ... }, ...] }
 * Collapse both into a single human-readable string for our { error } shape.
 */
export function extractServiceError(data: unknown): string {
  const fallback = "The analysis failed. Please try again.";
  if (!data || typeof data !== "object") return fallback;

  const detail = (data as { detail?: unknown }).detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    if (first && typeof first === "object" && "msg" in first) {
      return String((first as { msg: unknown }).msg);
    }
  }
  return fallback;
}
