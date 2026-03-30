import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { getIronSession } from "iron-session";
import { sessionOptions, SessionData } from "@/lib/session";

// Pfade innerhalb /dashboard die eigene Auth haben und KEINE Discord-Session brauchen
const PUBLIC_DASHBOARD = ["/dashboard/bots", "/dashboard/admin"];

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (pathname.startsWith("/dashboard")) {
    // Bots-Seite und Admin-Panel haben eigene Auth (API-Key / Passwort)
    if (PUBLIC_DASHBOARD.some((p) => pathname.startsWith(p))) {
      return NextResponse.next();
    }

    const res = NextResponse.next();
    const session = await getIronSession<SessionData>(request, res, sessionOptions);

    if (!session.user) {
      return NextResponse.redirect(new URL("/", request.url));
    }
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*"],
};
