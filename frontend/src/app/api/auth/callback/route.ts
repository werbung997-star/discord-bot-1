import { NextRequest, NextResponse } from "next/server";
import { getSession } from "@/lib/session";

const TOKEN_URL = "https://discord.com/api/oauth2/token";
const API_BASE = "https://discord.com/api/v10";

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const code = searchParams.get("code");
  const state = searchParams.get("state");
  const error = searchParams.get("error");

  const appUrl        = (process.env.NEXT_PUBLIC_APP_URL      ?? "").trim();
  const clientId      = (process.env.DISCORD_CLIENT_ID        ?? "").trim();
  const clientSecret  = (process.env.DISCORD_CLIENT_SECRET    ?? "").trim();

  if (error) {
    return NextResponse.redirect(`${appUrl}/?error=access_denied`);
  }

  if (!code || !state) {
    return NextResponse.redirect(`${appUrl}/?error=missing_params`);
  }

  const session = await getSession();
  const savedState = (session as any).oauthState;

  if (state !== savedState) {
    return NextResponse.redirect(`${appUrl}/?error=invalid_state`);
  }

  try {
    const tokenRes = await fetch(TOKEN_URL, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        client_id: clientId,
        client_secret: clientSecret,
        grant_type: "authorization_code",
        code,
        redirect_uri: `${appUrl}/api/auth/callback`,
      }),
    });

    if (!tokenRes.ok) {
      throw new Error(`Discord token exchange failed: ${tokenRes.status}`);
    }

    const tokens = await tokenRes.json();
    const accessToken: string = tokens.access_token;

    const [userRes, guildsRes] = await Promise.all([
      fetch(`${API_BASE}/users/@me`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      }),
      fetch(`${API_BASE}/users/@me/guilds`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      }),
    ]);

    if (!userRes.ok || !guildsRes.ok) {
      throw new Error("Failed to fetch Discord user/guilds");
    }

    const user = await userRes.json();
    const guilds = await guildsRes.json();

    const managedGuilds = guilds.filter(
      (g: any) => (BigInt(g.permissions) & BigInt(0x20)) === BigInt(0x20)
    );

    session.user = {
      id: user.id,
      username: user.username,
      avatar: user.avatar,
      discriminator: user.discriminator,
    };
    session.guilds = managedGuilds;
    session.discordToken = accessToken;
    delete (session as any).oauthState;
    await session.save();

    return NextResponse.redirect(`${appUrl}/dashboard`);
  } catch (err) {
    console.error("OAuth callback error:", err);
    return NextResponse.redirect(`${appUrl}/?error=auth_failed`);
  }
}
