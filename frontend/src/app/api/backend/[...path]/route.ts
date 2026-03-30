import { NextRequest, NextResponse } from "next/server";
import { getSession } from "@/lib/session";
import DOMPurify from "isomorphic-dompurify";

const BACKEND_URL    = process.env.BACKEND_URL!;
const BACKEND_API_KEY = process.env.BACKEND_API_KEY!;
const MAX_BODY_SIZE   = 64 * 1024;

function sanitizeParams(params: URLSearchParams): URLSearchParams {
  const clean = new URLSearchParams();
  params.forEach((value, key) => {
    const cleanKey   = key.replace(/[^a-zA-Z0-9_-]/g, "").slice(0, 64);
    const cleanValue = DOMPurify.sanitize(value).slice(0, 512);
    if (cleanKey) clean.set(cleanKey, cleanValue);
  });
  return clean;
}

function isValidPath(path: string[]): boolean {
  return path.every((segment) => /^[a-zA-Z0-9_-]+$/.test(segment));
}

// Pfade die OHNE Discord-Session aufrufbar sind (API-Key reicht)
const PUBLIC_BACKEND_PATHS = new Set([
  "health",
  "access-keys/validate",
  "admin/verify-password",
]);

// Pfade die komplett ohne Discord-Session laufen (eigene Auth via API-Key)
const PUBLIC_PREFIXES = ["bots", "access-keys", "admin"];

function isPublicPath(path: string[]): boolean {
  const joined = path.join("/");
  if (PUBLIC_BACKEND_PATHS.has(joined)) return true;
  // Bot-Management + Key-Management + Admin: kein Discord-Login nötig
  return PUBLIC_PREFIXES.some(prefix => path[0] === prefix);
}

async function proxyRequest(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path } = await context.params;

  const session = await getSession();
  if (!isPublicPath(path) && !session.user) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  if (!isValidPath(path)) {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }

  const method     = request.method.toUpperCase();
  const apiPath    = path.join("/");
  const { searchParams } = new URL(request.url);
  const cleanParams = sanitizeParams(searchParams);

  const backendUrl = new URL(`/api/${apiPath}`, BACKEND_URL);
  cleanParams.forEach((v, k) => backendUrl.searchParams.set(k, v));

  const forwardHeaders: HeadersInit = {
    "X-API-Key":  BACKEND_API_KEY,
    "Content-Type": "application/json",
    "X-User-ID":  session.user?.id ?? "anonymous",
  };

  let body: string | undefined;
  if (method !== "GET" && method !== "DELETE") {
    try {
      const rawBody = await request.json();
      body = JSON.stringify(rawBody);
    } catch {
      // Kein Body oder ungültiges JSON – ok
    }
  }

  try {
    const backendRes = await fetch(backendUrl.toString(), {
      method,
      headers: forwardHeaders,
      body,
      signal: AbortSignal.timeout(15000),
    });
    const data = await backendRes.json().catch(() => null);
    return NextResponse.json(data, { status: backendRes.status });
  } catch (err) {
    console.error("Backend proxy error:", err);
    return NextResponse.json({ error: "Backend unavailable" }, { status: 502 });
  }
}

export const GET    = proxyRequest;
export const POST   = proxyRequest;
export const DELETE = proxyRequest;
export const PATCH  = proxyRequest;
