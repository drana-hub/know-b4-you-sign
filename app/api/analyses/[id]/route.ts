import { NextResponse } from "next/server";
import { SERVICE_URL, extractServiceError } from "@/lib/service";

/**
 * GET /api/analyses/[id] — proxy to one stored analysis, returned in the same
 * shape as a fresh analyze response so the UI can render it with ResultsView.
 *
 * In Next 15 the `params` for a dynamic route is a Promise — hence the await.
 */
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;

  try {
    const res = await fetch(`${SERVICE_URL}/analyses/${encodeURIComponent(id)}`, {
      cache: "no-store",
    });
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      return NextResponse.json({ error: extractServiceError(data) }, { status: res.status });
    }
    return NextResponse.json(data);
  } catch (error) {
    console.error("[proxy] analysis fetch unreachable:", error);
    return NextResponse.json(
      { error: "The analysis service is unavailable." },
      { status: 502 },
    );
  }
}
