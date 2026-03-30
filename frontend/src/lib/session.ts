import { SessionOptions } from "iron-session";
import { DiscordUser, DiscordGuild } from "./types";
import { cookies } from "next/headers";
import { getIronSession } from "iron-session";

export interface SessionData {
  user?: DiscordUser;
  guilds?: DiscordGuild[];
  discordToken?: string;
}

export const sessionOptions: SessionOptions = {
  password: process.env.SESSION_SECRET ?? "fallback_dev_secret_change_in_production_32ch",
  cookieName: "aiobot_sess",
  cookieOptions: {
    secure: process.env.NODE_ENV === "production",
    httpOnly: true,
    sameSite: "lax",
    maxAge: 60 * 60 * 24,
  },
};

export async function getSession() {
  return getIronSession<SessionData>(await cookies(), sessionOptions);
}
