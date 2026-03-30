import { NextResponse } from "next/server";
import { randomBytes } from "crypto";
import { getSession } from "@/lib/session";

const DISCORD_AUTH_URL = "https://discord.com/api/oauth2/authorize";
const SCOPES = "identify guilds";

export async function GET() {
  const state = randomBytes(16).toString("hex");

  const session = await getSession();
  (session as any).oauthState = state;
  await session.save();

  const appUrl   = (process.env.NEXT_PUBLIC_APP_URL ?? "").trim();
  const clientId = (process.env.DISCORD_CLIENT_ID ?? "").trim();

  const params = new URLSearchParams({
    client_id: clientId,
    redirect_uri: `${appUrl}/api/auth/callback`,
    response_type: "code",
    scope: SCOPES,
    state,
  });

  return NextResponse.redirect(`${DISCORD_AUTH_URL}?${params}`);
}
