import { NextResponse } from "next/server";
import { SERVICE_URL, extractServiceError } from "@/lib/service";

/**
 * GET /api/analyses — proxy to the service's recent-analyses list (history).
 */
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const res = await fetch(`${SERVICE_URL}/analyses`, { cache: "no-store" });
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      return NextResponse.json({ error: extractServiceError(data) }, { status: res.status });
    }
    return NextResponse.json(data);
  } catch (error) {
    console.error("[proxy] analyses list unreachable:", error);
    return NextResponse.json(
      { error: "The analysis service is unavailable." },
      { status: 502 },
    );
  }
}
