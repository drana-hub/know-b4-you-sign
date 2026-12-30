import { NextResponse } from "next/server";
import { SERVICE_URL, extractServiceError } from "@/lib/service";

/**
 * POST /api/analyze
 *
 * Phase 1: this is now a thin PROXY. The AI logic and request validation moved
 * to the Python FastAPI service; this route just forwards the body server-to-
 * server and relays the response. Two reasons it stays a proxy rather than the
 * browser calling FastAPI directly:
 *   - the UI keeps calling a same-origin /api/* path (no CORS, no client config),
 *   - the browser never needs to know the service's address.
 *
 * The Anthropic key no longer lives in this Next app at all — it's in the
 * service's env now.
 */
export const runtime = "nodejs";
export const dynamic = "force-dynamic";
// A long contract can take Claude a while, and one retry is allowed.
export const maxDuration = 120;

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }

  try {
    const res = await fetch(`${SERVICE_URL}/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        // The public service answers only our server, and counts per visitor.
        // Vercel sets x-real-ip itself, so a visitor cannot fake it.
        "x-service-token": process.env.SERVICE_TOKEN ?? "",
        "x-visitor-ip": request.headers.get("x-real-ip") ?? "unknown",
      },
      body: JSON.stringify(body),
    });

    const data = await res.json().catch(() => null);

    if (!res.ok) {
      // FastAPI returns {detail: "..."} for HTTPException and {detail: [...]}
      // for validation errors. Normalize both into our {error} shape.
      return NextResponse.json(
        { error: extractServiceError(data) },
        { status: res.status },
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error("[proxy] analyze service unreachable:", error);
    return NextResponse.json(
      { error: "The analysis service is unavailable. Is it running on port 8000?" },
      { status: 502 },
    );
  }
}
