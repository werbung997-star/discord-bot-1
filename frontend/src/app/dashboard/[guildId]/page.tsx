import { redirect } from "next/navigation";
import { getSession } from "@/lib/session";
import GuildDashboard from "@/components/GuildDashboard";

interface Props {
  params: Promise<{ guildId: string }>;
}

export default async function GuildPage({ params }: Props) {
  const session = await getSession();
  if (!session.user) redirect("/");

  const { guildId } = await params;

  const guild = session.guilds?.find((g) => g.id === guildId);
  if (!guild) redirect("/dashboard");

  let settings = {};
  let backendOnline = false;
  try {
    const backendRes = await fetch(
      `${process.env.BACKEND_URL}/api/guild/${guildId}/settings`,
      {
        headers: {
          "X-API-Key": process.env.BACKEND_API_KEY!,
          "X-User-ID": session.user.id,
        },
        cache: "no-store",
        signal: AbortSignal.timeout(10000),
      }
    );
    if (backendRes.ok) {
      const data = await backendRes.json();
      // Sicherstellen dass wir ein Settings-Objekt bekommen, nicht {ok: true}
      settings = (data && typeof data === "object" && "join_enabled" in data) ? data : {};
      backendOnline = true;
    }
  } catch {
    backendOnline = false;
  }

  return (
    <GuildDashboard
      guild={guild}
      initialSettings={settings}
      user={session.user}
      backendOnline={backendOnline}
    />
  );
}
