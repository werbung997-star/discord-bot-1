import { redirect } from "next/navigation";
import { getSession } from "@/lib/session";
import Link from "next/link";
import { DiscordGuild } from "@/lib/types";
import LogoutButton from "@/components/LogoutButton";

function avatarUrl(guild: DiscordGuild) {
  if (!guild.icon) return null;
  return `https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.webp?size=64`;
}

export default async function DashboardPage() {
  const session = await getSession();
  if (!session.user) redirect("/");

  const { user, guilds = [] } = session;

  return (
    <div className="min-h-screen bg-[#0D0D0D]">
      <header className="border-b border-[#1f1f1f] px-6 py-4 flex items-center justify-between">
        <h1 className="text-xl font-bold text-[#5865F2]">AIO Dashboard</h1>
        <div className="flex items-center gap-4">
          <Link href="/dashboard/admin"
            className="text-xs text-[#8e8ea0] hover:text-[#5865F2] transition-colors flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-[#5865F2]/10">
            🔐 Keys
          </Link>
          <span className="text-sm text-[#8e8ea0]">
            {user.username}
          </span>
          <LogoutButton />
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-10">
        <h2 className="text-2xl font-bold mb-2">Deine Server</h2>
        <p className="text-[#8e8ea0] mb-8">Wähle einen Server den du verwalten möchtest.</p>

        {guilds.length === 0 ? (
          <div className="text-center py-20 text-[#8e8ea0]">
            <p>Keine verwaltbaren Server gefunden.</p>
            <p className="text-sm mt-2">Du benötigst die Berechtigung &ldquo;Server verwalten&rdquo;.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {guilds.map((guild) => (
              <Link
                key={guild.id}
                href={`/dashboard/${guild.id}`}
                className="bg-[#161616] hover:bg-[#1f1f1f] border border-[#2a2a2a] rounded-xl p-5 flex items-center gap-4 transition-colors group"
              >
                {avatarUrl(guild) ? (
                  <img
                    src={avatarUrl(guild)!}
                    alt={guild.name}
                    width={48}
                    height={48}
                    className="rounded-full"
                  />
                ) : (
                  <div className="w-12 h-12 rounded-full bg-[#5865F2] flex items-center justify-center font-bold text-lg">
                    {guild.name.charAt(0)}
                  </div>
                )}
                <span className="font-semibold group-hover:text-[#5865F2] transition-colors truncate">
                  {guild.name}
                </span>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
