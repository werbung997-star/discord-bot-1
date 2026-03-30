"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import Link from "next/link";
import { DiscordGuild, DiscordUser, GuildSettings } from "@/lib/types";
import Toggle from "./Toggle";
import Toast from "./Toast";
import LogoutButton from "./LogoutButton";

interface Props {
  guild: DiscordGuild;
  initialSettings: Partial<GuildSettings>;
  user: DiscordUser;
  backendOnline: boolean;
}

type Tab = "overview" | "botsettings" | "joinmessage" | "verification" | "moderation" | "automod" | "warnings" | "automation" | "support" | "levels" | "logs" | "status" | "embeds" | "dmjoin" | "roleall" | "invitetracker" | "reactionroles";

const NAV: { id: Tab; label: string; icon: string }[] = [
  { id: "overview",      label: "Übersicht",         icon: "⚙" },
  { id: "botsettings",   label: "Bot Einstellungen",  icon: "🤖" },
  { id: "joinmessage",   label: "Join Message",      icon: "👋" },
  { id: "verification",  label: "Verification",      icon: "✅" },
  { id: "moderation",    label: "Moderation",        icon: "🛡" },
  { id: "automod",       label: "Auto-Moderation",   icon: "🤖" },
  { id: "warnings",      label: "Warning System",    icon: "⚠" },
  { id: "automation",    label: "Automatisierung",   icon: "⚡" },
  { id: "support",       label: "Support / Tickets", icon: "🎫" },
  { id: "embeds",        label: "Embed Creator",     icon: "✉" },
  { id: "dmjoin",        label: "DM bei Join",       icon: "📨" },
  { id: "roleall",       label: "Role-All",          icon: "🎭" },
  { id: "invitetracker", label: "Invite Tracker",    icon: "🔗" },
  { id: "reactionroles", label: "Reaction Roles",    icon: "🎭" },
  { id: "levels",        label: "Levels & XP",       icon: "⭐" },
  { id: "logs",          label: "Server-Logs",       icon: "📋" },
  { id: "status",        label: "Bot-Status",        icon: "🔵" },
];

export default function GuildDashboard({ guild, initialSettings, user, backendOnline: initialBackendOnline }: Props) {
  const STORAGE_KEY = `guild_settings_${guild.id}`;

  const [tab, setTab] = useState<Tab>("overview");
  const [settings, setSettings] = useState<Partial<GuildSettings>>(initialSettings);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: "success" | "error" } | null>(null);
  const [backendOnline, setBackendOnline] = useState(initialBackendOnline);

  // Client-seitiger Health-Check alle 10 Sekunden
  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch("/api/backend/health", { cache: "no-store" });
        setBackendOnline(res.ok);
      } catch {
        setBackendOnline(false);
      }
    };
    if (!initialBackendOnline) check(); // sofort prüfen wenn offline
    const id = setInterval(check, 10000);
    return () => clearInterval(id);
  }, [initialBackendOnline]);

  // Beim Laden: localStorage-Werte in Felder füllen die Backend null zurückgibt
  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const stored: Partial<GuildSettings> = JSON.parse(raw);
      // Backend-Werte überschreiben localStorage – außer wenn Backend null/undefined zurückgibt
      setSettings((prev) => {
        const merged: any = { ...stored };
        for (const k of Object.keys(prev) as (keyof GuildSettings)[]) {
          const v = (prev as any)[k];
          if (v !== null && v !== undefined && v !== "") {
            merged[k] = v;
          }
        }
        return merged;
      });
    } catch {}
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [STORAGE_KEY]);

  // Bei jeder Änderung: in localStorage speichern
  useEffect(() => {
    if (typeof window !== "undefined" && Object.keys(settings).length > 0) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    }
  }, [settings, STORAGE_KEY]);

  const showToast = useCallback((msg: string, type: "success" | "error" = "success") => {
    setToast({ msg, type });
    setTimeout(() => setToast(null), 3000);
  }, []);

  const set = useCallback((key: string, value: any) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
  }, []);

  async function save() {
    setSaving(true);
    try {
      const res = await fetch(`/api/backend/guild/${guild.id}/settings`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      if (!res.ok) throw new Error(await res.text());
      showToast("Einstellungen gespeichert!");
    } catch (e: any) {
      showToast("Fehler beim Speichern: " + e.message, "error");
    } finally {
      setSaving(false);
    }
  }

  const guildIcon = guild.icon
    ? `https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.webp?size=32`
    : null;

  return (
    <div className="flex h-screen overflow-hidden bg-[#0D0D0D]">
      <aside className="w-64 shrink-0 bg-[#0a0a0a] border-r border-[#1f1f1f] flex flex-col">
        <div className="p-4 border-b border-[#1f1f1f] flex items-center gap-3">
          {guildIcon ? (
            <img src={guildIcon} alt="" className="w-8 h-8 rounded-full" />
          ) : (
            <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-sm font-bold">
              {guild.name.charAt(0)}
            </div>
          )}
          <span className="font-semibold truncate text-sm">{guild.name}</span>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV.map((item) => (
            <button
              key={item.id}
              onClick={() => setTab(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                tab === item.id
                  ? "bg-[#5865F2] text-white font-semibold"
                  : "text-[#8e8ea0] hover:bg-[#161616] hover:text-white"
              }`}
            >
              <span>{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="p-4 border-t border-[#1f1f1f] space-y-2">
          <Link
            href="/dashboard"
            className="block text-center text-xs text-[#8e8ea0] hover:text-white transition-colors py-1"
          >
            ← Alle Server
          </Link>
          <LogoutButton />
        </div>
      </aside>

      <main className="flex-1 overflow-hidden flex flex-col min-h-0">
        {!backendOnline && (
          <div className="bg-[#ed4245]/10 border-b border-[#ed4245]/40 text-[#ed4245] px-6 py-2.5 text-sm flex items-center gap-2 flex-shrink-0">
            <span>⚠</span>
            <span>Backend nicht erreichbar. Einstellungen werden nicht geladen oder gespeichert.</span>
          </div>
        )}

        <div className={`flex-1 min-h-0 ${(tab === "verification" || tab === "support" || tab === "embeds" || tab === "joinmessage" || tab === "botsettings") ? "overflow-hidden" : "overflow-y-auto"} ${tab === "overview" || tab === "botsettings" || tab === "joinmessage" || tab === "verification" || tab === "warnings" || tab === "support" || tab === "embeds" ? "" : "p-8"}`}>
          {tab === "overview" && (
            <OverviewTab guild={guild} settings={settings} />
          )}
          {tab === "botsettings" && (
            <BotSettingsTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "joinmessage" && (
            <JoinMessageTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "verification" && (
            <VerificationTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "warnings" && (
            <WarningTab settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "support" && (
            <SupportTab settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "embeds" && (
            <EmbedCreatorTab guildId={guild.id} />
          )}
          {tab === "dmjoin" && (
            <DmJoinTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "roleall" && (
            <RoleallTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "invitetracker" && (
            <InviteTrackerTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab === "reactionroles" && (
            <ReactionRolesTab guild={guild} settings={settings} set={set} save={save} saving={saving} />
          )}
          {tab !== "overview" && tab !== "botsettings" && tab !== "joinmessage" && tab !== "verification" && tab !== "warnings" && tab !== "support" && tab !== "embeds" && tab !== "dmjoin" && tab !== "roleall" && tab !== "invitetracker" && tab !== "reactionroles" && (
            <div className="max-w-3xl mx-auto">
              {tab === "moderation" && <ModerationTab settings={settings} set={set} />}
              {tab === "automod"    && <AutoModTab    settings={settings} set={set} />}
              {tab === "automation" && <AutomationTab settings={settings} set={set} />}
              {tab === "levels"     && <LevelsTab     settings={settings} set={set} />}
              {tab === "logs"       && <LogsTab       settings={settings} set={set} />}
              {tab === "status"     && <StatusTab     settings={settings} set={set} />}
              <div className="mt-8 flex justify-end">
                <button
                  onClick={save}
                  disabled={saving}
                  className="bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold px-6 py-2.5 rounded-lg transition-colors"
                >
                  {saving ? "Speichert..." : "Speichern"}
                </button>
              </div>
            </div>
          )}
        </div>
      </main>

      {toast && <Toast message={toast.msg} type={toast.type} />}
    </div>
  );
}

// ── Helpers ──────────────────────────────────────────────────────────────────

function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <div className={`bg-[#161616] border border-[#2a2a2a] rounded-xl p-5 mb-4 ${className}`}>
      {children}
    </div>
  );
}

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="mb-4">
      <label className="block text-sm font-medium text-white mb-1">{label}</label>
      {hint && <p className="text-xs text-[#8e8ea0] mb-2">{hint}</p>}
      {children}
    </div>
  );
}

function Input({ value, onChange, placeholder, type = "text" }: {
  value: string; onChange: (v: string) => void; placeholder?: string; type?: string;
}) {
  return (
    <input
      type={type}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none transition-colors"
    />
  );
}

function Textarea({ value, onChange, placeholder }: {
  value: string; onChange: (v: string) => void; placeholder?: string;
}) {
  return (
    <textarea
      rows={3}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none resize-none transition-colors"
    />
  );
}

function BannerInput({ value, onChange, placeholder }: {
  value: string; onChange: (v: string) => void; placeholder?: string;
}) {
  const isBase64 = value.startsWith("data:");
  const isValid = !value || value.startsWith("http");
  return (
    <div>
      <Input value={value} onChange={onChange} placeholder={placeholder} />
      {isBase64 && (
        <p className="text-xs text-[#ed4245] mt-1">
          ⚠ Base64-Bilder werden von Discord nicht unterstützt. Nutze eine direkte Bild-URL (z.B. von <span className="underline">imgur.com</span>).
        </p>
      )}
      {!isBase64 && !isValid && value && (
        <p className="text-xs text-[#ed4245] mt-1">⚠ URL muss mit https:// beginnen.</p>
      )}
    </div>
  );
}

function resolveVars(text: string, guildName: string) {
  return text
    .replace(/\{user\.mention\}/g, "@BeispielUser")
    .replace(/\{user\}/g, "BeispielUser")
    .replace(/\{server\}/g, guildName)
    .replace(/\{memberCount\}/g, "1.234")
    .replace(/\{level\}/g, "5");
}

interface EmbedPreviewProps {
  title: string;
  message: string;
  bannerUrl: string;
  color: string;
  guildName: string;
  memberCount?: string;
  serverEmoji?: string;
  membersEmoji?: string;
  showServer?: boolean;
  showMemberCount?: boolean;
}

function DiscordEmbedPreview({
  title, message, bannerUrl, color, guildName,
  serverEmoji = "🌐", membersEmoji = "👥",
  showServer = true, showMemberCount = true,
}: EmbedPreviewProps) {
  const borderColor = color && /^#[0-9a-fA-F]{6}$/.test(color) ? color : "#5865F2";
  const resolvedMsg = message ? resolveVars(message, guildName) : "";
  const resolvedTitle = title ? resolveVars(title, guildName) : "";

  return (
    <div className="bg-[#2b2d31] rounded-xl overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}` }}>
      <div className="p-4">
        {resolvedTitle && (
          <p className="font-bold text-white text-base mb-1">{resolvedTitle}</p>
        )}
        {resolvedMsg && (
          <p className="text-[#dbdee1] text-sm mb-3">{resolvedMsg}</p>
        )}
        {(showServer || showMemberCount) && (
          <div className="flex gap-6 mb-3">
            {showServer && (
              <div>
                <p className="text-xs text-[#8e8ea0] mb-0.5">{serverEmoji} Server</p>
                <p className="text-sm font-semibold text-white">{guildName}</p>
              </div>
            )}
            {showMemberCount && (
              <div>
                <p className="text-xs text-[#8e8ea0] mb-0.5">{membersEmoji} Mitglieder</p>
                <p className="text-sm font-semibold text-white">1.234</p>
              </div>
            )}
          </div>
        )}
        {bannerUrl && (
          <div className="rounded-lg overflow-hidden mt-2 min-h-[40px]">
            <img
              src={bannerUrl}
              alt="Banner"
              className="w-full object-cover max-h-48"
              onError={(e) => {
                const img = e.target as HTMLImageElement;
                img.style.display = "none";
                const placeholder = img.nextElementSibling as HTMLElement;
                if (placeholder) placeholder.style.display = "flex";
              }}
            />
            <div
              className="w-full bg-[#1e1f22] rounded flex items-center justify-center gap-2 text-[#8e8ea0] text-xs py-4"
              style={{ display: "none" }}
            >
              🖼️ <span>Banner gesetzt — Vorschau nicht verfügbar (URL abgelaufen)</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Overview Tab ─────────────────────────────────────────────────────────────

function OverviewTab({ guild, settings }: {
  guild: DiscordGuild;
  settings: Partial<GuildSettings>;
}) {
  const [botInfo, setBotInfo] = useState<any>(null);
  const [loadingInfo, setLoadingInfo] = useState(true);

  useEffect(() => {
    fetch(`/api/backend/bots/by-guild/${guild.id}`, { cache: "no-store" })
      .then(r => r.ok ? r.json() : null)
      .then(d => { if (d) setBotInfo(d); setLoadingInfo(false); })
      .catch(() => setLoadingInfo(false));
  }, [guild.id]);

  const guildIcon = guild.icon
    ? `https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.webp?size=64`
    : null;

  const moduleList = [
    { key: "join_enabled",            label: "Join Message",      icon: "👋" },
    { key: "leave_enabled",           label: "Leave Message",     icon: "👋" },
    { key: "boost_enabled",           label: "Boost Message",     icon: "🚀" },
    { key: "verify_enabled",          label: "Verification",      icon: "✅" },
    { key: "tickets_enabled",         label: "Tickets",           icon: "🎫" },
    { key: "levels_enabled",          label: "Levels & XP",       icon: "⭐" },
    { key: "antispam_enabled",        label: "Anti-Spam",         icon: "🛡" },
    { key: "antiad_enabled",          label: "Anti-Ad",           icon: "🚫" },
    { key: "status_enabled",          label: "Bot-Status",        icon: "🔵" },
    { key: "dm_join_enabled",         label: "DM bei Join",       icon: "📨" },
    { key: "invite_tracker_enabled",  label: "Invite Tracker",    icon: "🔗" },
    { key: "tickets_reminder_enabled",label: "Ticket Reminder",   icon: "🔔" },
    { key: "tickets_autoclose_enabled",label:"Auto-Close",        icon: "⏰" },
    { key: "tickets_feedback_enabled",label: "Ticket Feedback",   icon: "📋" },
    { key: "warn_dm_on_warn",         label: "Warn DM",           icon: "⚠" },
  ];

  const activeModuleCount = moduleList.filter(m => (settings as any)[m.key]).length;
  const isOnline = botInfo?.status === "online";

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <h2 className="text-xl font-bold text-white mb-1">Übersicht</h2>
      <p className="text-xs text-[#8e8ea0] mb-6">Allgemeine Informationen zu deinem Bot und Server</p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        {/* Server-Info */}
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-wider mb-3">Discord Server</p>
          <div className="flex items-center gap-3">
            {guildIcon
              ? <img src={guildIcon} alt="" className="w-12 h-12 rounded-xl" />
              : <div className="w-12 h-12 rounded-xl bg-[#5865F2] flex items-center justify-center text-white font-bold text-lg">{guild.name[0]}</div>
            }
            <div>
              <p className="text-white font-bold">{guild.name}</p>
              <p className="text-xs text-[#8e8ea0] font-mono mt-0.5">ID: {guild.id}</p>
            </div>
          </div>
        </div>

        {/* Bot-Info */}
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-wider mb-3">Bot Status</p>
          {loadingInfo ? (
            <div className="flex items-center gap-2 text-[#8e8ea0] text-sm">
              <div className="w-4 h-4 border-2 border-[#5865F2] border-t-transparent rounded-full animate-spin" />
              Lädt...
            </div>
          ) : botInfo ? (
            <div className="flex items-center gap-3">
              {botInfo.bot_avatar
                ? <img src={botInfo.bot_avatar} alt="" className="w-12 h-12 rounded-full" />
                : <div className="w-12 h-12 rounded-full bg-[#5865F2] flex items-center justify-center text-white font-bold text-lg">B</div>
              }
              <div>
                <p className="text-white font-bold">{botInfo.bot_name || "Bot"}</p>
                <div className="flex items-center gap-1.5 mt-0.5">
                  <span className={`w-2 h-2 rounded-full ${isOnline ? "bg-[#3ba55c]" : "bg-[#ed4245]"}`} />
                  <span className={`text-xs font-semibold ${isOnline ? "text-[#3ba55c]" : "text-[#ed4245]"}`}>
                    {isOnline ? "Online" : botInfo.status === "error" ? "Fehler" : "Offline"}
                  </span>
                </div>
                {botInfo.pid && <p className="text-xs text-[#555] font-mono mt-0.5">PID: {botInfo.pid}</p>}
              </div>
            </div>
          ) : (
            <div className="text-sm text-[#8e8ea0]">Kein Bot für diesen Server gefunden.</div>
          )}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5 text-center">
          <p className="text-3xl font-bold text-[#5865F2]">{activeModuleCount}</p>
          <p className="text-xs text-[#8e8ea0] mt-1">Aktive Module</p>
        </div>
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5 text-center">
          <p className="text-3xl font-bold text-white">{botInfo?.guild_count ?? "—"}</p>
          <p className="text-xs text-[#8e8ea0] mt-1">Server</p>
        </div>
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5 text-center">
          <p className="text-3xl font-bold text-white">{botInfo?.pid ?? "—"}</p>
          <p className="text-xs text-[#8e8ea0] mt-1">PID</p>
        </div>
      </div>

      {/* Modul-Status Grid */}
      <div className="bg-[#161616] border border-[#2a2a2a] rounded-xl p-5">
        <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-wider mb-4">Modul-Status</p>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
          {moduleList.map(m => {
            const active = !!(settings as any)[m.key];
            return (
              <div
                key={m.key}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg border text-sm ${
                  active
                    ? "border-[#3ba55c]/40 bg-[#3ba55c]/10 text-[#3ba55c]"
                    : "border-[#2a2a2a] bg-[#0f0f0f] text-[#555]"
                }`}
              >
                <span className="text-base">{m.icon}</span>
                <span className="truncate font-medium text-xs">{m.label}</span>
                <span className={`ml-auto shrink-0 w-1.5 h-1.5 rounded-full ${active ? "bg-[#3ba55c]" : "bg-[#555]"}`} />
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ── Join Message Tab ─────────────────────────────────────────────────────────

type WelcomeTab = "join" | "leave" | "boost";

function JoinMessageTab({ guild, settings, set, save, saving }: {
  guild: DiscordGuild;
  settings: Partial<GuildSettings>;
  set: <K extends keyof GuildSettings>(key: K, value: GuildSettings[K]) => void;
  save: () => void;
  saving: boolean;
}) {
  const [activeWelcomeTab, setActiveWelcomeTab] = useState<WelcomeTab>("join");

  const s = settings;
  const previewTitle =
    activeWelcomeTab === "join" ? (s.join_title ?? "Willkommen!")
    : activeWelcomeTab === "leave" ? (s.leave_title ?? "Auf Wiedersehen!")
    : (s.boost_title ?? "Server Boost!");

  const previewMessage =
    activeWelcomeTab === "join" ? (s.join_message ?? "Willkommen {user} auf dem Server!")
    : activeWelcomeTab === "leave" ? (s.leave_message ?? "{user} hat den Server verlassen.")
    : (s.boost_message ?? "Danke {user} für den Boost!");

  const previewBanner =
    activeWelcomeTab === "join" ? (s.join_banner ?? "")
    : activeWelcomeTab === "leave" ? (s.leave_banner ?? "")
    : (s.boost_banner ?? "");

  const previewColor =
    activeWelcomeTab === "join" ? (s.join_color ?? "#5865F2")
    : activeWelcomeTab === "leave" ? (s.leave_color ?? "#5865F2")
    : (s.boost_color ?? "#ff73fa");

  return (
    <div className="flex h-full min-h-0">
      {/* Left: Config */}
      <div className="flex-1 overflow-y-auto p-6 border-r border-[#1f1f1f]" style={{ maxWidth: "520px" }}>
        <h2 className="text-lg font-bold mb-1">Welcome System</h2>
        <p className="text-xs text-[#8e8ea0] mb-5">Customize the settings for this module</p>

        {/* Channel IDs */}
        <Card>
          <Field label="Join Channel ID" hint="Channel for welcome messages">
            <Input
              value={String(s.join_channel ?? "")}
              onChange={(v) => set("join_channel", v ? Number(v) : null)}
              placeholder="148507382482652364"
            />
          </Field>
          <Field label="Leave Channel ID" hint="Channel for farewell messages">
            <Input
              value={String(s.leave_channel ?? "")}
              onChange={(v) => set("leave_channel", v ? Number(v) : null)}
              placeholder="148507382482652364"
            />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Toggle
              label="Show Server Field"
              checked={s.show_server_field ?? true}
              onChange={(v) => set("show_server_field", v)}
            />
            <Toggle
              label="Show Member Count"
              checked={s.show_member_count ?? true}
              onChange={(v) => set("show_member_count", v)}
            />
          </div>
        </Card>

        {/* Tab switcher */}
        <div className="flex gap-1 bg-[#0a0a0a] rounded-lg p-1 mb-4">
          {(["join", "leave", "boost"] as WelcomeTab[]).map((t) => (
            <button
              key={t}
              onClick={() => setActiveWelcomeTab(t)}
              className={`flex-1 py-1.5 rounded-md text-sm font-medium transition-colors capitalize ${
                activeWelcomeTab === t
                  ? "bg-[#5865F2] text-white"
                  : "text-[#8e8ea0] hover:text-white"
              }`}
            >
              {t === "join" ? "Join" : t === "leave" ? "Leave" : "Boost"}
            </button>
          ))}
        </div>

        {/* Join settings */}
        {activeWelcomeTab === "join" && (
          <Card>
            <Toggle
              label="Join-Nachrichten aktivieren"
              checked={s.join_enabled ?? false}
              onChange={(v) => set("join_enabled", v)}
            />
            <div className="mt-4 space-y-3">
              <Field label="Join Embed Title">
                <Input value={s.join_title ?? ""} onChange={(v) => set("join_title", v || null)} placeholder="Willkommen!" />
              </Field>
              <Field label="Join Message" hint="Placeholders: {user}, {server}, {memberCount}">
                <Textarea
                  value={s.join_message ?? ""}
                  onChange={(v) => set("join_message", v || null)}
                  placeholder="Willkommen {user} auf dem Server! 🎉"
                />
              </Field>
              <Field label="Join Banner/Image URL" hint="Direkte Bild-URL (https://...) — kein Base64">
                <BannerInput
                  value={s.join_banner ?? ""}
                  onChange={(v) => set("join_banner", v || null)}
                  placeholder="https://i.imgur.com/beispiel.png"
                />
              </Field>
              <Field label="Embed Color (Hex)">
                <div className="flex gap-2 items-center">
                  <input
                    type="color"
                    value={s.join_color ?? "#5865F2"}
                    onChange={(e) => set("join_color", e.target.value)}
                    className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent"
                  />
                  <Input value={s.join_color ?? "#5865F2"} onChange={(v) => set("join_color", v || "#5865F2")} placeholder="#5865F2" />
                </div>
              </Field>
              <Field label="Join Emoji" hint="Emoji in join embed (Default: 🎉)">
                <Input value={s.join_emoji ?? ""} onChange={(v) => set("join_emoji", v || null)} placeholder="🎉" />
              </Field>
            </div>
          </Card>
        )}

        {/* Leave settings */}
        {activeWelcomeTab === "leave" && (
          <Card>
            <Toggle
              label="Leave-Nachrichten aktivieren"
              checked={s.leave_enabled ?? false}
              onChange={(v) => set("leave_enabled", v)}
            />
            <div className="mt-4 space-y-3">
              <Field label="Leave Embed Title">
                <Input value={s.leave_title ?? ""} onChange={(v) => set("leave_title", v || null)} placeholder="Auf Wiedersehen!" />
              </Field>
              <Field label="Leave Message" hint="Placeholders: {user}, {server}, {memberCount}">
                <Textarea
                  value={s.leave_message ?? ""}
                  onChange={(v) => set("leave_message", v || null)}
                  placeholder="{user} hat den Server verlassen. 👋"
                />
              </Field>
              <Field label="Leave Banner/Image URL" hint="Direkte Bild-URL (https://...) — kein Base64">
                <BannerInput value={s.leave_banner ?? ""} onChange={(v) => set("leave_banner", v || null)} placeholder="https://i.imgur.com/beispiel.png" />
              </Field>
              <Field label="Embed Color (Hex)">
                <div className="flex gap-2 items-center">
                  <input
                    type="color"
                    value={s.leave_color ?? "#5865F2"}
                    onChange={(e) => set("leave_color", e.target.value)}
                    className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent"
                  />
                  <Input value={s.leave_color ?? "#5865F2"} onChange={(v) => set("leave_color", v || "#5865F2")} placeholder="#5865F2" />
                </div>
              </Field>
              <Field label="Leave Emoji" hint="Emoji in leave embed (Default: 👋)">
                <Input value={s.leave_emoji ?? ""} onChange={(v) => set("leave_emoji", v || null)} placeholder="👋" />
              </Field>
            </div>
          </Card>
        )}

        {/* Boost settings */}
        {activeWelcomeTab === "boost" && (
          <Card>
            <Toggle
              label="Boost-Nachrichten aktivieren"
              checked={s.boost_enabled ?? false}
              onChange={(v) => set("boost_enabled", v)}
            />
            <div className="mt-4 space-y-3">
              <Field label="Boost Embed Title">
                <Input value={s.boost_title ?? ""} onChange={(v) => set("boost_title", v || null)} placeholder="Server Boost!" />
              </Field>
              <Field label="Boost Message" hint="Placeholders: {user}, {server}, {memberCount}">
                <Textarea
                  value={s.boost_message ?? ""}
                  onChange={(v) => set("boost_message", v || null)}
                  placeholder="Danke {user} für den Boost! 💜"
                />
              </Field>
              <Field label="Boost Banner/Image URL" hint="Direkte Bild-URL (https://...) — kein Base64">
                <BannerInput value={s.boost_banner ?? ""} onChange={(v) => set("boost_banner", v || null)} placeholder="https://i.imgur.com/beispiel.png" />
              </Field>
              <Field label="Embed Color (Hex)">
                <div className="flex gap-2 items-center">
                  <input
                    type="color"
                    value={s.boost_color ?? "#ff73fa"}
                    onChange={(e) => set("boost_color", e.target.value)}
                    className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent"
                  />
                  <Input value={s.boost_color ?? "#ff73fa"} onChange={(v) => set("boost_color", v || "#ff73fa")} placeholder="#ff73fa" />
                </div>
              </Field>
            </div>
          </Card>
        )}

        {/* Shared emoji settings */}
        <Card>
          <h3 className="text-sm font-semibold mb-3 text-[#8e8ea0] uppercase tracking-wide">Globale Emojis</h3>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Members Emoji" hint="Before member count (Default: 👥)">
              <Input value={s.members_emoji ?? ""} onChange={(v) => set("members_emoji", v || null)} placeholder="👥" />
            </Field>
            <Field label="Server Emoji" hint="Before server name (Default: 🌐)">
              <Input value={s.server_emoji ?? ""} onChange={(v) => set("server_emoji", v || null)} placeholder="🌐" />
            </Field>
          </div>
        </Card>

        {/* Save + Reset */}
        <div className="flex gap-3 mt-2">
          <button
            onClick={() => {
              set("join_title", null); set("join_message", null); set("join_banner", null); set("join_color", "#5865F2");
              set("leave_title", null); set("leave_message", null); set("leave_banner", null); set("leave_color", "#5865F2");
              set("boost_title", null); set("boost_message", null); set("boost_banner", null); set("boost_color", "#ff73fa");
            }}
            className="flex items-center gap-2 text-sm text-[#8e8ea0] hover:text-white border border-[#2a2a2a] hover:border-[#5865F2] px-4 py-2 rounded-lg transition-colors"
          >
            ↺ Reset
          </button>
          <button
            onClick={save}
            disabled={saving}
            className="flex-1 flex items-center justify-center gap-2 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold px-6 py-2 rounded-lg transition-colors text-sm"
          >
            💾 {saving ? "Speichert..." : "Save"}
          </button>
        </div>
      </div>

      {/* Right: Live Preview */}
      <div className="flex-1 overflow-y-auto p-6 bg-[#111111]">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-[#43b581]" />
            <span className="text-sm font-medium text-[#8e8ea0]">Live Previews</span>
          </div>
        </div>

        {/* Preview tab switcher */}
        <div className="flex gap-1 bg-[#0a0a0a] rounded-lg p-1 mb-5 w-fit">
          {(["join", "leave"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setActiveWelcomeTab(t)}
              className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors capitalize ${
                activeWelcomeTab === t
                  ? "bg-[#5865F2] text-white"
                  : "text-[#8e8ea0] hover:text-white"
              }`}
            >
              {t === "join" ? "Join" : "Leave"}
            </button>
          ))}
        </div>

        <p className="text-xs text-[#8e8ea0] uppercase tracking-wider mb-3 font-semibold">
          {activeWelcomeTab.toUpperCase()}-NACHRICHT
        </p>

        <DiscordEmbedPreview
          title={previewTitle ?? ""}
          message={previewMessage ?? ""}
          bannerUrl={previewBanner ?? ""}
          color={previewColor ?? "#5865F2"}
          guildName={guild.name}
          serverEmoji={s.server_emoji ?? "🌐"}
          membersEmoji={s.members_emoji ?? "👥"}
          showServer={s.show_server_field ?? true}
          showMemberCount={s.show_member_count ?? true}
        />
      </div>
    </div>
  );
}

// ── Verification Tab ─────────────────────────────────────────────────────────

function VerifyPreview({ guild, s }: { guild: DiscordGuild; s: Partial<GuildSettings> }) {
  const titleEmoji   = (s as any).verify_title_emoji   || "✅";
  const statsEmoji   = (s as any).verify_stats_emoji   || "📊";
  const buttonEmoji  = (s as any).verify_button_emoji  || "✅";
  const counterEmoji = (s as any).verify_counter_emoji || "👥";
  const count        = (s as any).verify_count         || 0;
  const color        = (s as any).verify_embed_color   || "#5865F2";
  const borderColor  = /^#[0-9a-fA-F]{6}$/.test(color) ? color : "#5865F2";

  const title = ((s as any).verify_embed_title || "Verifizierung").replace("{server}", guild.name);
  const desc  = ((s as any).verify_embed_desc  || "Klicke auf Verifizieren um Zugriff zu erhalten.").replace("{server}", guild.name);
  const content = (s as any).verify_embed_content || "";
  const footer  = ((s as any).verify_footer_text || "").replace("{server}", guild.name);
  const banner    = (s as any).verify_banner_url    || "";
  const thumbnail = (s as any).verify_thumbnail_url || "";

  return (
    <div>
      <p className="text-xs text-[#8e8ea0] uppercase tracking-wider mb-3 font-semibold">VERIFIZIERUNGS-PANEL</p>
      <div className="bg-[#2b2d31] rounded-xl overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}` }}>
        <div className="p-4 relative">
          {thumbnail && thumbnail.startsWith("http") && (
            <img src={thumbnail} alt="" className="absolute top-4 right-4 w-14 h-14 rounded-full object-cover" onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }} />
          )}
          <p className="font-bold text-white text-base mb-1">{titleEmoji} {title}</p>
          <p className="text-[#dbdee1] text-sm mb-3">{desc}</p>
          {content && (
            <p className="text-[#dbdee1] text-sm mb-3 whitespace-pre-wrap">{content}</p>
          )}
          <div className="bg-[#232428] rounded-lg p-3 mb-3">
            <p className="text-xs font-semibold text-[#8e8ea0] mb-0.5">{statsEmoji} Statistik</p>
            <p className="text-sm text-white">{count} Nutzer bereits verifiziert.</p>
          </div>
          {banner && banner.startsWith("http") && (
            <img src={banner} alt="Banner" className="w-full rounded-lg object-cover max-h-40 mt-2" onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }} />
          )}
          {footer && <p className="text-xs text-[#8e8ea0] mt-3 pt-2 border-t border-[#3a3a3a]">{footer}</p>}
        </div>
        <div className="px-4 pb-4 flex gap-2">
          <button className="flex items-center gap-1.5 bg-[#43b581] hover:bg-[#3aa574] text-white text-sm font-semibold px-4 py-2 rounded-md transition-colors">
            {buttonEmoji} Verifizieren
          </button>
          <button className="flex items-center gap-1.5 bg-[#4e5058] text-[#dbdee1] text-sm px-4 py-2 rounded-md cursor-default" disabled>
            {counterEmoji} Verifiziert: {count}
          </button>
        </div>
      </div>
    </div>
  );
}

function VerificationTab({ guild, settings, set, save, saving }: {
  guild: DiscordGuild;
  settings: Partial<GuildSettings>;
  set: (key: string, value: any) => void;
  save: () => void;
  saving: boolean;
}) {
  const s = settings as any;

  return (
    <div className="flex h-full min-h-0">
      {/* Left: Config */}
      <div className="flex-1 overflow-y-auto p-6 border-r border-[#1f1f1f]" style={{ maxWidth: "520px" }}>
        <h2 className="text-lg font-bold mb-1">Verification</h2>
        <p className="text-xs text-[#8e8ea0] mb-5">Customize the settings for this module</p>

        <Card>
          <Toggle label="Verification aktivieren" checked={s.verify_enabled ?? false} onChange={(v: boolean) => set("verify_enabled", v)} />
          <div className="mt-4 space-y-3">
            <Field label="Verification Channel ID" hint="Channel where the panel is sent">
              <Input value={String(s.verify_channel ?? "")} onChange={(v) => set("verify_channel", v || null)} placeholder="123456789" />
            </Field>
            <Field label="Verifizierte-Rollen ID" hint="Rolle die nach Verifizierung vergeben wird">
              <Input value={String(s.verify_role ?? "")} onChange={(v) => set("verify_role", v || null)} placeholder="Rollen-ID eingeben..." />
            </Field>
          </div>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">EMBED-DESIGN</div>

        <Card>
          <Field label="Embed Title" hint="Placeholder: {server}">
            <Input value={s.verify_embed_title ?? ""} onChange={(v) => set("verify_embed_title", v || null)} placeholder="Willkommen auf {server}" />
          </Field>
          <Field label="Embed Description" hint="Main description of the embed">
            <Input value={s.verify_embed_desc ?? ""} onChange={(v) => set("verify_embed_desc", v || null)} placeholder="Verifiziere dich, um Zugriff auf alle Inhalte zu erhalten." />
          </Field>
          <Field label="Embed Inhalt" hint="Gesamter Embed-Text mit Markdown-Formatierung. Nutze **fett** für Überschriften.">
            <Textarea value={s.verify_embed_content ?? ""} onChange={(v) => set("verify_embed_content", v || null)} placeholder={"**Verifizierungsprozess**\n• Klicke auf Verifizieren\n• Erhalte automatisch deine Rolle"} />
          </Field>
          <Field label="Embed Color (Hex)">
            <div className="flex gap-2 items-center">
              <input type="color" value={s.verify_embed_color ?? "#5865F2"} onChange={(e) => set("verify_embed_color", e.target.value)} className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent" />
              <Input value={s.verify_embed_color ?? "#5865F2"} onChange={(v) => set("verify_embed_color", v || "#5865F2")} placeholder="#5865F2" />
            </div>
          </Field>
          <Field label="Footer Text" hint="Placeholder: {server}">
            <Input value={s.verify_footer_text ?? ""} onChange={(v) => set("verify_footer_text", v || null)} placeholder="My Server" />
          </Field>
          <Field label="Banner URL" hint="Large image at bottom of embed (https://...)">
            <BannerInput value={s.verify_banner_url ?? ""} onChange={(v) => set("verify_banner_url", v || null)} placeholder="https://i.imgur.com/..." />
          </Field>
          <Field label="Thumbnail URL" hint="Small image at top right of embed (https://...)">
            <BannerInput value={s.verify_thumbnail_url ?? ""} onChange={(v) => set("verify_thumbnail_url", v || null)} placeholder="https://i.imgur.com/..." />
          </Field>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">BUTTON EMOJIS</div>
        <Card>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Title Emoji" hint="Default: ✅">
              <Input value={s.verify_title_emoji ?? ""} onChange={(v) => set("verify_title_emoji", v || null)} placeholder="✅" />
            </Field>
            <Field label="Statistics Emoji" hint="Default: 📊">
              <Input value={s.verify_stats_emoji ?? ""} onChange={(v) => set("verify_stats_emoji", v || null)} placeholder="📊" />
            </Field>
            <Field label="Verify Button Emoji" hint="Default: ✅">
              <Input value={s.verify_button_emoji ?? ""} onChange={(v) => set("verify_button_emoji", v || null)} placeholder="✅" />
            </Field>
            <Field label="Verified Counter Emoji" hint="Default: 👥">
              <Input value={s.verify_counter_emoji ?? ""} onChange={(v) => set("verify_counter_emoji", v || null)} placeholder="👥" />
            </Field>
          </div>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">ENGLISCHE VERSION</div>
        <Card>
          <Toggle label="Enable English" checked={s.verify_en_enabled ?? false} onChange={(v: boolean) => set("verify_en_enabled", v)} />
          {s.verify_en_enabled && (
            <div className="mt-4 space-y-3">
              <Field label="Embed Title (EN)">
                <Input value={s.verify_en_title ?? ""} onChange={(v) => set("verify_en_title", v || null)} placeholder="Welcome to {server}" />
              </Field>
              <Field label="Embed Description (EN)">
                <Input value={s.verify_en_desc ?? ""} onChange={(v) => set("verify_en_desc", v || null)} placeholder="Verify yourself to access all content." />
              </Field>
              <Field label="Embed Inhalt (EN)">
                <Textarea value={s.verify_en_content ?? ""} onChange={(v) => set("verify_en_content", v || null)} placeholder={"**Verification Process**\n• Click Verify\n• Get your role automatically"} />
              </Field>
            </div>
          )}
        </Card>

        <div className="flex gap-3 mt-2">
          <button onClick={() => { set("verify_embed_title", null); set("verify_embed_desc", null); set("verify_embed_content", null); set("verify_embed_color", "#5865F2"); set("verify_footer_text", null); }} className="flex items-center gap-2 text-sm text-[#8e8ea0] hover:text-white border border-[#2a2a2a] hover:border-[#5865F2] px-4 py-2 rounded-lg transition-colors">
            ↺ Reset
          </button>
          <button onClick={save} disabled={saving} className="flex-1 flex items-center justify-center gap-2 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold px-6 py-2 rounded-lg transition-colors text-sm">
            💾 {saving ? "Speichert..." : "Save"}
          </button>
        </div>

        <div className="mt-5 bg-[#1f1f1f] border border-[#2a2a2a] rounded-xl p-4 text-sm text-[#8e8ea0]">
          <p className="font-semibold text-white mb-1">Panel senden</p>
          <p>Nach dem Speichern das Panel mit dem Slash-Command aktivieren:</p>
          <code className="bg-[#0a0a0a] px-2 py-0.5 rounded text-[#5865F2] mt-1 inline-block">/verify-setup</code>
          <p className="mt-2">Zähler zurücksetzen: <code className="bg-[#0a0a0a] px-2 py-0.5 rounded text-[#5865F2]">/verify-reset</code></p>
        </div>
      </div>

      {/* Right: Live Preview */}
      <div className="flex-1 overflow-y-auto p-6 bg-[#111111]">
        <div className="flex items-center gap-2 mb-5">
          <div className="w-2 h-2 rounded-full bg-[#43b581]" />
          <span className="text-sm font-medium text-[#8e8ea0]">Live Previews</span>
        </div>
        <VerifyPreview guild={guild} s={settings} />
      </div>
    </div>
  );
}

// ── Section Title ─────────────────────────────────────────────────────────────

function SectionTitle({ children }: { children: React.ReactNode }) {
  return <h2 className="text-xl font-bold mb-6 text-white">{children}</h2>;
}

function ModuleHeader({ icon, title, subtitle }: { icon: string; title: string; subtitle: string }) {
  return (
    <div className="flex items-center gap-3 mb-6">
      <div className="w-9 h-9 rounded-lg bg-[#1f1f1f] border border-[#2a2a2a] flex items-center justify-center text-lg">
        {icon}
      </div>
      <div>
        <h2 className="text-base font-bold text-white">{title}</h2>
        <p className="text-xs text-[#8e8ea0]">{subtitle}</p>
      </div>
    </div>
  );
}

function TagList({ items, onAdd, onRemove, placeholder }: {
  items: string[]; onAdd: (v: string) => void; onRemove: (i: number) => void; placeholder: string;
}) {
  const [input, setInput] = useState("");

  const handleAdd = (e: React.MouseEvent | React.KeyboardEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const val = input.trim();
    if (!val) return;
    onAdd(val);
    setInput("");
  };

  return (
    <div>
      <div className="flex gap-2 mb-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") handleAdd(e); }}
          placeholder={placeholder}
          className="flex-1 bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 text-white text-sm focus:border-[#5865F2] outline-none"
        />
        <button
          type="button"
          onClick={handleAdd}
          className="w-9 h-9 bg-[#5865F2] hover:bg-[#4752c4] rounded-lg flex items-center justify-center text-white font-bold text-lg transition-colors flex-shrink-0"
        >+</button>
      </div>
      {items.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mt-2">
          {items.map((item, i) => (
            <span key={i} className="flex items-center gap-1 bg-[#2a2a2a] text-[#dbdee1] text-xs px-2.5 py-1 rounded-full">
              {item}
              <button type="button" onClick={(e) => { e.preventDefault(); onRemove(i); }} className="text-[#8e8ea0] hover:text-[#ed4245] ml-1 leading-none">×</button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function ModerationTab({ settings, set }: any) {
  const s = settings;
  const logChannels = [
    { key: "role_log_channel",       label: "Role Log Channel ID",       hint: "Channel for role assign/remove logs" },
    { key: "joinleave_log_channel",  label: "Join/Leave Log Channel ID", hint: "Channel for member join/leave logs" },
    { key: "voice_log_channel",      label: "Voice Log Channel ID",      hint: "Channel for voice channel logs" },
    { key: "message_log_channel",    label: "Message Log Channel ID",    hint: "Channel for deleted/edited messages" },
    { key: "ban_kick_log_channel",   label: "Ban/Kick Log Channel ID",   hint: "Channel for ban & kick logs" },
    { key: "channel_log_channel",    label: "Channel Log Channel ID",    hint: "Channel for channel create/delete logs" },
    { key: "nickname_log_channel",   label: "Nickname Log Channel ID",   hint: "Channel for nickname changes" },
    { key: "server_log_channel",     label: "Server Log Channel ID",     hint: "Channel for server settings changes" },
    { key: "ghostping_log_channel",  label: "Ghostping Log Channel ID",  hint: "Channel for ghostping logs (deleted messages with pings)" },
  ];
  return (
    <div>
      <ModuleHeader icon="🛡" title="Moderation" subtitle="Customize the settings for this module" />
      <Card>
        {logChannels.map(({ key, label, hint }) => (
          <Field key={key} label={label} hint={hint}>
            <Input value={String(s[key] ?? "")} onChange={(v) => set(key, v || null)} placeholder="123456789" />
          </Field>
        ))}
      </Card>
      <Card>
        <h3 className="font-semibold mb-4">Anti-Spam</h3>
        <Toggle label="Anti-Spam aktivieren" checked={s.antispam_enabled ?? false} onChange={(v: boolean) => set("antispam_enabled", v)} />
        {s.antispam_enabled && (
          <div className="mt-4 grid grid-cols-2 gap-4">
            <Field label="Max. Nachrichten">
              <input type="number" min={1} max={50} value={s.antispam_threshold ?? 5} onChange={(e) => set("antispam_threshold", Number(e.target.value))} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" />
            </Field>
            <Field label="Zeitfenster (Sek.)">
              <input type="number" min={1} max={60} value={s.antispam_interval ?? 5} onChange={(e) => set("antispam_interval", Number(e.target.value))} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" />
            </Field>
          </div>
        )}
      </Card>
      <Card>
        <h3 className="font-semibold mb-4">Anti-Ad</h3>
        <Toggle label="Discord-Einladungslinks blockieren" checked={s.antiad_enabled ?? false} onChange={(v: boolean) => set("antiad_enabled", v)} />
      </Card>
      <Card>
        <h3 className="font-semibold mb-4">Mod-Log & Mute-Rolle</h3>
        <Field label="Mod-Log Kanal-ID">
          <Input value={String(s.mod_log_channel ?? "")} onChange={(v) => set("mod_log_channel", v || null)} placeholder="Channel-ID" />
        </Field>
        <Field label="Mute-Rolle ID">
          <Input value={String(s.mute_role ?? "")} onChange={(v) => set("mute_role", v || null)} placeholder="Rollen-ID" />
        </Field>
      </Card>
    </div>
  );
}

function AutoModTab({ settings, set }: any) {
  const s = settings;
  const bypass: string[]     = s.automod_bypass_roles  || [];
  const words: string[]      = s.blacklisted_words     || [];
  const links: string[]      = s.blocked_links         || [];

  return (
    <div>
      <ModuleHeader icon="🤖" title="Auto-Moderation" subtitle="Customize the settings for this module" />
      <Card>
        <Field label="Log Channel ID" hint="Channel for AutoMod log messages">
          <Input value={String(s.automod_log_channel ?? "")} onChange={(v) => set("automod_log_channel", v || null)} placeholder="123456789" />
        </Field>
      </Card>
      <Card>
        <Field label="Bypass Role IDs" hint="Roles exempt from auto-moderation">
          <TagList
            items={bypass}
            onAdd={(v) => set("automod_bypass_roles", [...bypass, v])}
            onRemove={(i) => set("automod_bypass_roles", bypass.filter((_, idx) => idx !== i))}
            placeholder="Enter role ID..."
          />
        </Field>
      </Card>
      <Card>
        <Field label="Blacklisted Words" hint="Forbidden words that are automatically deleted">
          <TagList
            items={words}
            onAdd={(v) => set("blacklisted_words", [...words, v])}
            onRemove={(i) => set("blacklisted_words", words.filter((_, idx) => idx !== i))}
            placeholder="Enter word..."
          />
        </Field>
      </Card>
      <Card>
        <Field label="Blocked Links" hint="Links/domains that are automatically blocked">
          <TagList
            items={links}
            onAdd={(v) => set("blocked_links", [...links, v])}
            onRemove={(i) => set("blocked_links", links.filter((_, idx) => idx !== i))}
            placeholder="https://example.com"
          />
        </Field>
      </Card>
    </div>
  );
}

// ── Warning Tab (2-Panel Layout) ─────────────────────────────────────────────

type WarnPreviewTab = "warn" | "dm_warn" | "dm_action";

function WarnEmbedPreview({ s }: { s: any }) {
  const [pt, setPt] = useState<WarnPreviewTab>("warn");
  const color = s.warn_embed_color || "#FEE75C";
  const border = /^#[0-9a-fA-F]{6}$/.test(color) ? color : "#FEE75C";
  const wEmoji = s.warn_emoji || "⚠️";
  const lEmoji = s.warn_list_emoji || "📋";
  const rEmoji = s.warn_reason_emoji || "📛";
  const mEmoji = s.warn_moderator_emoji || "🔵";
  const fUser  = s.warn_field_user        || "User";
  const fMod   = s.warn_field_moderator   || "Moderator";
  const fReason= s.warn_field_reason      || "Reason";
  const fWarns = s.warn_field_warnings    || "Warnings";
  const fRemBy = s.warn_field_removed_by  || "Removed by";
  const fReaWas= s.warn_field_reason_was  || "Reason was";
  const fRem   = s.warn_field_remaining   || "Remaining";
  const title  = s.warn_title             || "Warning";
  const swTitle= (s.warn_showwarns_title  || "Warnings — {user}").replace("{user}", "BeispielUser");
  const dmMsg  = s.warn_dm_message        || "Du wurdest von {moderator} verwarnt!\n\nGrund: {reason}\nVerwarnungen: {count}/{max}";
  const dmAct  = s.warn_dm_action_message || "Du wurdest aus dem Server {action}!\n\nGrund: Maximale Verwarnungen ({count}/{max}) erreicht.";

  const EmbedBox = ({ children, label }: { children: React.ReactNode; label: string }) => (
    <div>
      <p className="text-xs text-[#8e8ea0] uppercase tracking-wider mb-2 font-semibold">{label}</p>
      <div className="bg-[#2b2d31] rounded-xl overflow-hidden" style={{ borderLeft: `4px solid ${border}` }}>
        <div className="p-4">{children}</div>
      </div>
    </div>
  );

  return (
    <div>
      <div className="flex items-center gap-2 mb-4">
        <div className="w-2 h-2 rounded-full bg-[#43b581]" />
        <span className="text-sm font-medium text-[#8e8ea0]">Live Previews</span>
      </div>
      <div className="flex gap-1 bg-[#0a0a0a] rounded-lg p-1 mb-5 w-fit text-xs">
        {(["warn", "dm_warn", "dm_action"] as WarnPreviewTab[]).map((t) => (
          <button key={t} onClick={() => setPt(t)}
            className={`px-3 py-1.5 rounded-md font-medium transition-colors ${pt === t ? "bg-[#5865F2] text-white" : "text-[#8e8ea0] hover:text-white"}`}>
            {t === "warn" ? "/warn Command" : t === "dm_warn" ? "DM Warn-Nachricht" : "Auto Aktion DM"}
          </button>
        ))}
      </div>

      {pt === "warn" && (
        <div className="space-y-4">
          <EmbedBox label="/WARN COMMAND">
            <p className="font-bold text-white mb-2">{wEmoji} {title}</p>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{fUser}</p><p className="text-[#5865F2]">@BeispielUser</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{fMod}</p><p className="text-[#5865F2]">@Moderator</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{rEmoji} {fReason}</p><p className="text-white">Spam in #allgemein</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{wEmoji} {fWarns}</p><p className="text-white">1/3</p></div>
            </div>
          </EmbedBox>
          <EmbedBox label="/SHOWWARNS COMMAND">
            <p className="font-bold text-white mb-2">{lEmoji} {swTitle}</p>
            <div className="space-y-2 text-sm text-[#dbdee1]">
              <div className="bg-[#232428] rounded p-2">
                <p className="text-xs text-[#8e8ea0]">#1 — 01.01.2025</p>
                <p>{rEmoji} Spam in #allgemein</p>
                <p>{mEmoji} @Admin</p>
              </div>
              <div className="bg-[#232428] rounded p-2">
                <p className="text-xs text-[#8e8ea0]">#2 — 15.01.2025</p>
                <p>{rEmoji} Beleidigung</p>
                <p>{mEmoji} @Admin</p>
              </div>
            </div>
            <p className="text-xs text-[#8e8ea0] mt-2">2/3 {fWarns}</p>
          </EmbedBox>
          <EmbedBox label="/REMOVEWARN COMMAND">
            <p className="font-bold text-white mb-2">🗑 Verwarnung entfernt</p>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{fUser}</p><p className="text-[#5865F2]">@BeispielUser</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{fRemBy}</p><p className="text-[#5865F2]">@Moderator</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{fReaWas}</p><p className="text-white">Spam in #allgemein</p></div>
              <div><p className="text-[#8e8ea0] text-xs mb-0.5">{wEmoji} {fRem}</p><p className="text-white">1/3</p></div>
            </div>
          </EmbedBox>
        </div>
      )}

      {pt === "dm_warn" && (
        <EmbedBox label="DM-NACHRICHT BEI VERWARNUNG">
          <p className="text-[#dbdee1] text-sm whitespace-pre-wrap">
            {dmMsg.replace("{moderator}", "@Moderator").replace("{reason}", "Spam in #allgemein").replace("{count}", "1").replace("{max}", "3")}
          </p>
        </EmbedBox>
      )}

      {pt === "dm_action" && (
        <EmbedBox label="DM-NACHRICHT BEI AUTO-AKTION">
          <p className="text-[#dbdee1] text-sm whitespace-pre-wrap">
            {dmAct.replace("{action}", "gekickt").replace("{count}", "3").replace("{max}", "3")}
          </p>
        </EmbedBox>
      )}
    </div>
  );
}

function WarningTab({ settings, set, save, saving }: {
  settings: any; set: (k: string, v: any) => void; save: () => void; saving: boolean;
}) {
  const s = settings;
  const authRoles: string[] = s.warn_authorized_roles || [];

  return (
    <div className="flex h-full min-h-0">
      <div className="flex-1 overflow-y-auto p-6 border-r border-[#1f1f1f]" style={{ maxWidth: "520px" }}>
        <ModuleHeader icon="⚠" title="Warning System" subtitle="Customize the settings for this module" />

        <Card>
          <Field label="Log Channel ID" hint="Channel for warning logs">
            <Input value={String(s.warn_log_channel ?? "")} onChange={(v) => set("warn_log_channel", v || null)} placeholder="123456789" />
          </Field>
          <Field label="Max Warnings" hint="Number of warnings until auto-action">
            <input type="number" min={1} max={20} value={s.warn_max_warnings ?? 3}
              onChange={(e) => set("warn_max_warnings", Number(e.target.value))}
              className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" />
          </Field>
          <Field label="Auto-Action" hint="Action when max warnings reached">
            <select value={s.warn_auto_action ?? "none"} onChange={(e) => set("warn_auto_action", e.target.value)}
              className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none">
              <option value="none">none</option>
              <option value="kick">kick</option>
              <option value="ban">ban</option>
              <option value="mute">mute</option>
            </select>
          </Field>
          <Field label="Authorized Role IDs" hint="Roles that can use /warn">
            <TagList
              items={authRoles}
              onAdd={(v) => set("warn_authorized_roles", [...authRoles, v])}
              onRemove={(i) => set("warn_authorized_roles", authRoles.filter((_, idx) => idx !== i))}
              placeholder="Enter role ID..."
            />
          </Field>
          <Field label="Embed Color (Hex)">
            <div className="flex gap-2 items-center">
              <input type="color" value={s.warn_embed_color ?? "#FEE75C"} onChange={(e) => set("warn_embed_color", e.target.value)}
                className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent" />
              <Input value={s.warn_embed_color ?? "#FEE75C"} onChange={(v) => set("warn_embed_color", v || "#FEE75C")} placeholder="#FEE75C" />
            </div>
          </Field>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">EMBED-TEXTE</div>
        <Card>
          <Field label="Warn Title"><Input value={s.warn_title ?? "Warning"} onChange={(v) => set("warn_title", v || "Warning")} placeholder="Warning" /></Field>
          <Field label="Warn DM Title"><Input value={s.warn_dm_title ?? "Warning received"} onChange={(v) => set("warn_dm_title", v || "Warning received")} placeholder="Warning received" /></Field>
          <Field label="Showwarns Title" hint="Placeholder: {user}"><Input value={s.warn_showwarns_title ?? "Warnings — {user}"} onChange={(v) => set("warn_showwarns_title", v || "Warnings — {user}")} placeholder="Warnings — {user}" /></Field>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">FELD-BEZEICHNUNGEN</div>
        <Card>
          <div className="grid grid-cols-2 gap-3">
            {[
              ["warn_field_user", "Field: User", "User"],
              ["warn_field_moderator", "Field: Moderator", "Moderator"],
              ["warn_field_reason", "Field: Reason", "Reason"],
              ["warn_field_warnings", "Field: Warnings", "Warnings"],
              ["warn_field_removed_by", "Field: Removed by", "Removed by"],
              ["warn_field_reason_was", "Field: Reason was", "Reason was"],
              ["warn_field_remaining", "Field: Remaining", "Remaining"],
            ].map(([key, label, ph]) => (
              <Field key={key} label={label}>
                <Input value={s[key] ?? ph} onChange={(v) => set(key, v || ph)} placeholder={ph} />
              </Field>
            ))}
          </div>
          <Field label="No Permission" hint="Message when lacking permission">
            <Input value={s.warn_no_permission ?? "You don't have permission..."} onChange={(v) => set("warn_no_permission", v || "You don't have permission...")} placeholder="You don't have permission..." />
          </Field>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">DM-NACHRICHTEN</div>
        <Card>
          <Field label="DM on Warning">
            <select value={s.warn_dm_on_warn ? "enabled" : "disabled"} onChange={(e) => set("warn_dm_on_warn", e.target.value === "enabled")}
              className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none">
              <option value="disabled">Disabled</option>
              <option value="enabled">Enabled</option>
            </select>
          </Field>
          <Field label="DM Warn Message" hint="Placeholders: {moderator}, {reason}, {count}, {max}">
            <Textarea value={s.warn_dm_message ?? "Du wurdest von {moderator} verwarnt!\n\nGrund: {reason}\nVerwarnungen: {count}/{max}"}
              onChange={(v) => set("warn_dm_message", v || null)}
              placeholder="Du wurdest von {moderator} verwarnt!" />
          </Field>
          <Field label="DM on Auto-Action">
            <select value={s.warn_dm_on_action ? "enabled" : "disabled"} onChange={(e) => set("warn_dm_on_action", e.target.value === "enabled")}
              className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none">
              <option value="disabled">Disabled</option>
              <option value="enabled">Enabled</option>
            </select>
          </Field>
          <Field label="DM Auto-Action Message" hint="Placeholders: {action}, {count}, {max}, {server}">
            <Textarea value={s.warn_dm_action_message ?? "Du wurdest aus dem Server {action}!\n\nGrund: Maximale Verwarnungen ({count}/{max}) erreicht."}
              onChange={(v) => set("warn_dm_action_message", v || null)}
              placeholder="Du wurdest aus dem Server {action}!" />
          </Field>
        </Card>

        <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">EMOJIS</div>
        <Card>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Warn Emoji" hint="Default: ⚠️"><Input value={s.warn_emoji ?? "⚠️"} onChange={(v) => set("warn_emoji", v || "⚠️")} placeholder="⚠️" /></Field>
            <Field label="List Emoji" hint="Default: 📋"><Input value={s.warn_list_emoji ?? "📋"} onChange={(v) => set("warn_list_emoji", v || "📋")} placeholder="📋" /></Field>
            <Field label="Reason Emoji" hint="Default: 📛"><Input value={s.warn_reason_emoji ?? "📛"} onChange={(v) => set("warn_reason_emoji", v || "📛")} placeholder="📛" /></Field>
            <Field label="Moderator Emoji" hint="Default: 🔵"><Input value={s.warn_moderator_emoji ?? "🔵"} onChange={(v) => set("warn_moderator_emoji", v || "🔵")} placeholder="🔵" /></Field>
          </div>
        </Card>

        <div className="flex gap-3 mt-4">
          <button type="button" onClick={(e) => { e.preventDefault(); set("warn_title", "Warning"); set("warn_dm_title", "Warning received"); set("warn_showwarns_title", "Warnings — {user}"); set("warn_embed_color", "#FEE75C"); set("warn_emoji", "⚠️"); set("warn_list_emoji", "📋"); }} className="flex items-center gap-2 text-sm text-[#8e8ea0] hover:text-white border border-[#2a2a2a] hover:border-[#5865F2] px-4 py-2 rounded-lg transition-colors">
            ↺ Reset
          </button>
          <button onClick={save} disabled={saving}
            className="flex-1 flex items-center justify-center gap-2 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold px-6 py-2 rounded-lg transition-colors text-sm">
            💾 {saving ? "Speichert..." : "Save"}
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 bg-[#111111]">
        <WarnEmbedPreview s={settings} />
      </div>
    </div>
  );
}

function AutomationTab({ settings, set }: any) {
  return (
    <div>
      <SectionTitle>Automatisierung</SectionTitle>
      <Card><p className="text-[#8e8ea0] text-sm">Auto-Reply und Sticky-Message Konfiguration wird per Bot-Befehlen verwaltet (<code className="bg-[#1f1f1f] px-1 rounded">/autoreply add</code>, <code className="bg-[#1f1f1f] px-1 rounded">/sticky set</code>).</p></Card>
      <Card><h3 className="font-semibold mb-4">Reaction Roles</h3><p className="text-[#8e8ea0] text-sm">Verwende <code className="bg-[#1f1f1f] px-1 rounded">/reactionrole create</code> direkt in Discord um Reaction-Roles einzurichten.</p></Card>
    </div>
  );
}

function SupportTab({ settings, set, save, saving }: {
  settings: any; set: (k: string, v: any) => void; save: () => void; saving: boolean;
}) {
  const s = settings;
  const [subTab, setSubTab] = useState<"panel" | "ticket" | "cmds">("panel");
  const [previewTab, setPreviewTab] = useState<"panel" | "ticket">("panel");

  // Preview-Tab automatisch mit Sub-Tab synchronisieren
  const setSubTabSync = useCallback((t: "panel" | "ticket" | "cmds") => {
    setSubTab(t);
    if (t === "panel") setPreviewTab("panel");
    if (t === "ticket") setPreviewTab("ticket");
  }, []);

  type TicketCat = { emoji: string; name: string; desc: string; support_role: string; category_id: string; feedback: boolean; embed_title: string; embed_desc: string; embed_color: string; };
  const cats: TicketCat[] = (s.tickets_categories ?? []).map((item: any) => {
    if (typeof item === "string") {
      const sp = item.indexOf(" ");
      return { emoji: item.slice(0, sp) || "📋", name: item.slice(sp + 1) || item, desc: "", support_role: "", category_id: "", feedback: false, embed_title: "", embed_desc: "", embed_color: "" };
    }
    return { emoji: item.emoji ?? "📋", name: item.name ?? "", desc: item.desc ?? "", support_role: String(item.support_role ?? ""), category_id: String(item.category_id ?? ""), feedback: !!item.feedback, embed_title: item.embed_title ?? "", embed_desc: item.embed_desc ?? "", embed_color: item.embed_color ?? "" };
  });

  const [expandedCat, setExpandedCat] = useState<number | null>(null);
  function setCats(newCats: TicketCat[]) { set("tickets_categories", newCats); }
  function updateCat(i: number, patch: Partial<TicketCat>) { setCats(cats.map((c, idx) => idx === i ? { ...c, ...patch } : c)); }

  const panelColor  = s.tickets_panel_color  ?? "#5865F2";
  const embedColor  = s.tickets_embed_color  ?? "#57F287";
  const notifyColor = s.tickets_notify_color ?? "#FFA500";
  const feedbackColor = s.tickets_feedback_color ?? "#FFD700";

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT PANEL ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f]" style={{ width: "520px", minWidth: "520px" }}>
        <ModuleHeader icon="🎫" title="Ticket-System" subtitle="Customize the settings for this module" />

        {/* Sub-Tab Nav */}
        <div className="flex gap-1 mb-5 bg-[#111] p-1 rounded-lg">
          {(["panel", "ticket", "cmds"] as const).map((t) => (
            <button key={t} type="button" onClick={() => setSubTabSync(t)}
              className={`flex-1 py-1.5 text-sm rounded-md transition-colors ${subTab === t ? "bg-[#5865F2] text-white font-semibold" : "text-[#8e8ea0] hover:text-white"}`}>
              {t === "panel" ? "Panel" : t === "ticket" ? "Ticket" : "Slash-Cmds"}
            </button>
          ))}
        </div>

        {/* ── PANEL SUB-TAB ── */}
        {subTab === "panel" && (
          <>
            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3">ALLGEMEIN</div>
            <Card>
              <Toggle label="Ticket-System aktivieren" checked={s.tickets_enabled ?? false} onChange={(v: boolean) => set("tickets_enabled", v)} />
              <div className="mt-4 grid grid-cols-2 gap-3">
                <Field label="Kategorie ID"><Input value={String(s.tickets_category ?? "")} onChange={(v) => set("tickets_category", v || null)} placeholder="Kategorie-ID" /></Field>
                <Field label="Log-Kanal ID"><Input value={String(s.tickets_log_channel ?? "")} onChange={(v) => set("tickets_log_channel", v || null)} placeholder="Kanal-ID" /></Field>
                <Field label="Support-Rolle ID"><Input value={String(s.tickets_support_role ?? "")} onChange={(v) => set("tickets_support_role", v || null)} placeholder="Rollen-ID" /></Field>
                <Field label="Panel-Kanal ID"><Input value={String(s.tickets_panel_channel ?? "")} onChange={(v) => set("tickets_panel_channel", v || null)} placeholder="Kanal-ID" /></Field>
                <Field label="Feedback-Kanal ID"><Input value={String(s.tickets_feedback_channel ?? "")} onChange={(v) => set("tickets_feedback_channel", v || null)} placeholder="Kanal-ID" /></Field>
                <Field label="Feedback Voice ID"><Input value={String(s.tickets_feedback_voice_channel ?? "")} onChange={(v) => set("tickets_feedback_voice_channel", v || null)} placeholder="Voice-ID" /></Field>
              </div>
              <Field label="Max Tickets/User" hint="Max gleichzeitige Tickets pro User">
                <input type="number" min={1} max={10} value={s.tickets_max_per_user ?? 1}
                  onChange={(e) => set("tickets_max_per_user", Number(e.target.value))}
                  className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" />
              </Field>
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">PANEL-DESIGN</div>
            <Card>
              <Field label="Titel"><Input value={s.tickets_panel_title ?? "Ticket-System"} onChange={(v) => set("tickets_panel_title", v)} placeholder="Ticket-System" /></Field>
              <Field label="Beschreibung"><Textarea value={s.tickets_panel_desc ?? "Wähle eine Kategorie für dein Anliegen:"} onChange={(v) => set("tickets_panel_desc", v)} placeholder="Wähle eine Kategorie..." /></Field>
              <Field label="Embed Farbe">
                <div className="flex gap-2 items-center">
                  <input type="color" value={panelColor} onChange={(e) => set("tickets_panel_color", e.target.value)} className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent" />
                  <Input value={panelColor} onChange={(v) => set("tickets_panel_color", v || "#5865F2")} placeholder="#5865F2" />
                </div>
              </Field>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Thumbnail URL"><Input value={s.tickets_thumbnail ?? ""} onChange={(v) => set("tickets_thumbnail", v || null)} placeholder="https://..." /></Field>
                <Field label="Bild URL"><Input value={s.tickets_panel_image ?? ""} onChange={(v) => set("tickets_panel_image", v || null)} placeholder="https://..." /></Field>
              </div>
              <Field label="Footer"><Input value={s.tickets_panel_footer ?? ""} onChange={(v) => set("tickets_panel_footer", v || null)} placeholder="Footer Text..." /></Field>
              <Field label="Warning-Text" hint="Warnung unter dem Panel">
                <Input value={s.tickets_warning ?? "⚠ Missbrauch führt zu einem Ban!"} onChange={(v) => set("tickets_warning", v)} placeholder="⚠ Missbrauch führt zu einem Ban!" />
              </Field>
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">TICKETKATEGORIEN</div>
            <div className="space-y-2">
              {cats.map((cat, i) => (
                <div key={i} className="bg-[#161616] border border-[#2a2a2a] rounded-xl overflow-hidden">
                  {/* Header – immer sichtbar */}
                  <div
                    className="flex items-center justify-between px-4 py-3 cursor-pointer hover:bg-[#1f1f1f] transition-colors select-none"
                    onClick={() => { const next = expandedCat === i ? null : i; setExpandedCat(next); if (next !== null) setPreviewTab("ticket"); }}
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-lg">{cat.emoji || "📋"}</span>
                      <span className="text-sm font-medium text-white">{cat.name || `Kategorie ${i + 1}`}</span>
                      {cat.category_id && <span className="text-[10px] text-[#8e8ea0] bg-[#0d0d0d] px-1.5 py-0.5 rounded">ID gesetzt</span>}
                    </div>
                    <div className="flex items-center gap-2">
                      <button type="button" onClick={(e) => { e.stopPropagation(); setCats(cats.filter((_, idx) => idx !== i)); if (expandedCat === i) setExpandedCat(null); }}
                        className="text-[#ed4245] hover:text-red-300 text-sm px-1">🗑️</button>
                      <span className="text-[#8e8ea0] text-xs">{expandedCat === i ? "▲" : "▼"}</span>
                    </div>
                  </div>

                  {/* Body – nur bei expandedCat === i */}
                  {expandedCat === i && (
                    <div className="px-4 pb-4 border-t border-[#2a2a2a] pt-3 space-y-2">
                      <div className="flex gap-2">
                        <input type="text" value={cat.name}
                          onChange={(e) => updateCat(i, { name: e.target.value })}
                          className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 flex-1 text-white text-sm outline-none focus:border-[#5865F2]"
                          placeholder="Name (z.B. Unterstützung)" />
                        <input type="text" value={cat.emoji}
                          onChange={(e) => updateCat(i, { emoji: e.target.value })}
                          className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-14 text-white text-center text-sm outline-none focus:border-[#5865F2]" maxLength={4}
                          placeholder="📋" />
                      </div>
                      <input type="text" value={cat.desc}
                        onChange={(e) => updateCat(i, { desc: e.target.value })}
                        className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm outline-none focus:border-[#5865F2]"
                        placeholder="Beschreibung (z.B. Allgemeine Hilfe)" />
                      <input type="text" value={cat.support_role}
                        onChange={(e) => updateCat(i, { support_role: e.target.value })}
                        className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm outline-none focus:border-[#5865F2]"
                        placeholder="Support-Rollen-ID für diese Kategorie" />
                      <input type="text" value={cat.category_id}
                        onChange={(e) => updateCat(i, { category_id: e.target.value })}
                        className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm outline-none focus:border-[#5865F2]"
                        placeholder="Discord-Kategorie-ID (wo Tickets geöffnet werden)" />

                      {/* Per-Kategorie Embed */}
                      <div className="border-t border-[#2a2a2a] pt-2 mt-1">
                        <div className="text-[10px] font-bold text-[#8e8ea0] uppercase tracking-widest mb-2">Ticket-Embed (optional – überschreibt globale Einstellung)</div>
                        <input type="text" value={cat.embed_title}
                          onChange={(e) => updateCat(i, { embed_title: e.target.value })}
                          className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm outline-none focus:border-[#5865F2] mb-2"
                          placeholder={`Titel (Standard: "${s.tickets_embed_title ?? "Ticket erstellt"}")`} />
                        <textarea value={cat.embed_desc}
                          onChange={(e) => updateCat(i, { embed_desc: e.target.value })}
                          className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm outline-none focus:border-[#5865F2] resize-none mb-2" rows={2}
                          placeholder={`Beschreibung (Standard: "${s.tickets_embed_desc ?? "Willkommen in deinem Ticket!"}")`} />
                        <div className="flex gap-2 items-center">
                          <input type="color" value={cat.embed_color || (s.tickets_embed_color ?? "#57F287")}
                            onChange={(e) => updateCat(i, { embed_color: e.target.value })}
                            className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent flex-shrink-0" />
                          <input type="text" value={cat.embed_color}
                            onChange={(e) => updateCat(i, { embed_color: e.target.value })}
                            className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 flex-1 text-white text-sm outline-none focus:border-[#5865F2]"
                            placeholder={`Farbe (Standard: ${s.tickets_embed_color ?? "#57F287"})`} />
                        </div>
                      </div>
                      <div className="flex items-center justify-between pt-1">
                        <div>
                          <div className="text-sm text-white font-medium">Feedback für diese Kategorie</div>
                          <div className="text-xs text-[#8e8ea0]">Rückmeldungs-DM nach Ticket-Schließung</div>
                        </div>
                        <button type="button" onClick={() => updateCat(i, { feedback: !cat.feedback })}
                          className={`relative w-11 h-6 rounded-full transition-colors flex-shrink-0 ${cat.feedback ? "bg-[#57F287]" : "bg-[#2a2a2a]"}`}>
                          <span className={`absolute top-0.5 w-5 h-5 bg-white rounded-full shadow transition-all ${cat.feedback ? "left-5" : "left-0.5"}`} />
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
              {cats.length < 10 && (
                <button type="button"
                  onClick={() => { const newIdx = cats.length; setCats([...cats, { emoji: "📋", name: "Neue Kategorie", desc: "", support_role: "", category_id: "", feedback: false, embed_title: "", embed_desc: "", embed_color: "" }]); setExpandedCat(newIdx); setPreviewTab("ticket"); }}
                  className="w-full border border-dashed border-[#2a2a2a] hover:border-[#5865F2] hover:text-[#5865F2] text-[#8e8ea0] rounded-xl py-3 text-sm transition-colors">
                  + Kategorie hinzufügen
                </button>
              )}
            </div>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">EMOJIS</div>
            <Card>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Close Emoji"><Input value={s.tickets_close_emoji ?? "🔒"} onChange={(v) => set("tickets_close_emoji", v || "🔒")} placeholder="🔒" /></Field>
                <Field label="Claim Emoji"><Input value={s.tickets_claim_emoji ?? "🎧"} onChange={(v) => set("tickets_claim_emoji", v || "🎧")} placeholder="🎧" /></Field>
                <Field label="Unclaim Emoji"><Input value={s.tickets_unclaim_emoji ?? "🔓"} onChange={(v) => set("tickets_unclaim_emoji", v || "🔓")} placeholder="🔓" /></Field>
                <Field label="Kategorie Emoji"><Input value={s.tickets_cat_emoji ?? "📋"} onChange={(v) => set("tickets_cat_emoji", v || "📋")} placeholder="📋" /></Field>
                <Field label="User Emoji"><Input value={s.tickets_user_emoji ?? "👤"} onChange={(v) => set("tickets_user_emoji", v || "👤")} placeholder="👤" /></Field>
                <Field label="Star Emoji"><Input value={s.tickets_star_emoji ?? "⭐"} onChange={(v) => set("tickets_star_emoji", v || "⭐")} placeholder="⭐" /></Field>
                <Field label="Feedback Emoji"><Input value={s.tickets_feedback_emoji ?? "📋"} onChange={(v) => set("tickets_feedback_emoji", v || "📋")} placeholder="📋" /></Field>
                <Field label="Warning Emoji"><Input value={s.tickets_warning_emoji ?? "⚠️"} onChange={(v) => set("tickets_warning_emoji", v || "⚠️")} placeholder="⚠️" /></Field>
                <Field label="Activity Emoji"><Input value={s.tickets_activity_emoji ?? "🟢"} onChange={(v) => set("tickets_activity_emoji", v || "🟢")} placeholder="🟢" /></Field>
                <Field label="Total Emoji"><Input value={s.tickets_total_emoji ?? "📋"} onChange={(v) => set("tickets_total_emoji", v || "📋")} placeholder="📋" /></Field>
                <Field label="Offen Emoji"><Input value={s.tickets_open_emoji ?? "🟢"} onChange={(v) => set("tickets_open_emoji", v || "🟢")} placeholder="🟢" /></Field>
                <Field label="Geschlossen Emoji"><Input value={s.tickets_closed_emoji ?? "🔴"} onChange={(v) => set("tickets_closed_emoji", v || "🔴")} placeholder="🔴" /></Field>
                <Field label="Unclaimed Emoji"><Input value={s.tickets_unclaimed_emoji ?? "⏰"} onChange={(v) => set("tickets_unclaimed_emoji", v || "⏰")} placeholder="⏰" /></Field>
              </div>
            </Card>
          </>
        )}

        {/* ── TICKET SUB-TAB ── */}
        {subTab === "ticket" && (
          <>
            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3">TICKET-EMBED</div>
            <Card>
              <Field label="Titel"><Input value={s.tickets_embed_title ?? "Ticket erstellt"} onChange={(v) => set("tickets_embed_title", v)} placeholder="Ticket erstellt" /></Field>
              <Field label="Beschreibung"><Textarea value={s.tickets_embed_desc ?? "Willkommen in deinem Ticket!"} onChange={(v) => set("tickets_embed_desc", v)} placeholder="Willkommen..." /></Field>
              <Field label="Embed Farbe">
                <div className="flex gap-2 items-center">
                  <input type="color" value={embedColor} onChange={(e) => set("tickets_embed_color", e.target.value)} className="w-10 h-10 rounded cursor-pointer border-0 bg-transparent" />
                  <Input value={embedColor} onChange={(v) => set("tickets_embed_color", v || "#57F287")} placeholder="#57F287" />
                </div>
              </Field>
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">CLAIM-ROLLEN</div>
            <Card>
              <div className="grid grid-cols-2 gap-3">
                <Field label="Claim-Rolle ID" hint="Rolle die claimen darf"><Input value={String(s.tickets_claim_role ?? "")} onChange={(v) => set("tickets_claim_role", v || null)} placeholder="Rollen-ID" /></Field>
                <Field label="Check-Claim-Rolle ID" hint="Rolle mit Claim-Übersicht"><Input value={String(s.tickets_checkclaim_role ?? "")} onChange={(v) => set("tickets_checkclaim_role", v || null)} placeholder="Rollen-ID" /></Field>
              </div>
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">ERINNERUNG</div>
            <Card>
              <Toggle label="Erinnerung aktivieren" checked={s.tickets_reminder_enabled ?? false} onChange={(v: boolean) => set("tickets_reminder_enabled", v)} />
              {s.tickets_reminder_enabled && (
                <div className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Emoji"><Input value={s.tickets_reminder_emoji ?? "🔔"} onChange={(v) => set("tickets_reminder_emoji", v || "🔔")} placeholder="🔔" /></Field>
                    <Field label="Titel"><Input value={s.tickets_reminder_title ?? "🔔 Erinnerung"} onChange={(v) => set("tickets_reminder_title", v)} placeholder="🔔 Erinnerung" /></Field>
                  </div>
                  <Field label="Beschreibung"><Textarea value={s.tickets_reminder_desc ?? ""} onChange={(v) => set("tickets_reminder_desc", v || null)} placeholder="Beschreibung..." /></Field>
                </div>
              )}
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">AUTO-CLOSE</div>
            <Card>
              <Toggle label="Auto-Close aktivieren" checked={s.tickets_autoclose_enabled ?? false} onChange={(v: boolean) => set("tickets_autoclose_enabled", v)} />
              {s.tickets_autoclose_enabled && (
                <div className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Emoji"><Input value={s.tickets_autoclose_emoji ?? "⏰"} onChange={(v) => set("tickets_autoclose_emoji", v || "⏰")} placeholder="⏰" /></Field>
                    <Field label="Titel"><Input value={s.tickets_autoclose_title ?? "⏰ Automatische Schließung"} onChange={(v) => set("tickets_autoclose_title", v)} placeholder="⏰ Auto-Schließung" /></Field>
                  </div>
                  <Field label="Beschreibung"><Textarea value={s.tickets_autoclose_desc ?? ""} onChange={(v) => set("tickets_autoclose_desc", v || null)} placeholder="Beschreibung..." /></Field>
                  <Field label="Abbruch Titel"><Input value={s.tickets_autoclose_cancelled_title ?? "✅ Ticket bleibt geöffnet"} onChange={(v) => set("tickets_autoclose_cancelled_title", v)} placeholder="✅ Ticket bleibt geöffnet" /></Field>
                  <Field label="Abbruch Text"><Textarea value={s.tickets_autoclose_cancelled_text ?? ""} onChange={(v) => set("tickets_autoclose_cancelled_text", v || null)} placeholder="Text..." /></Field>
                </div>
              )}
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">BENACHRICHTIGUNG</div>
            <Card>
              <Toggle label="Benachrichtigung aktivieren" checked={s.tickets_notify_enabled ?? false} onChange={(v: boolean) => set("tickets_notify_enabled", v)} />
              {s.tickets_notify_enabled && (
                <div className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Notify-Rolle ID"><Input value={String(s.tickets_notify_role ?? "")} onChange={(v) => set("tickets_notify_role", v || null)} placeholder="Rollen-ID" /></Field>
                    <Field label="Emoji"><Input value={s.tickets_notify_emoji ?? "🔔"} onChange={(v) => set("tickets_notify_emoji", v || "🔔")} placeholder="🔔" /></Field>
                    <Field label="Titel"><Input value={s.tickets_notify_title ?? "Ticket Benachrichtigung"} onChange={(v) => set("tickets_notify_title", v)} placeholder="Ticket Benachrichtigung" /></Field>
                    <Field label="Farbe">
                      <div className="flex gap-2 items-center">
                        <input type="color" value={notifyColor} onChange={(e) => set("tickets_notify_color", e.target.value)} className="w-8 h-8 rounded cursor-pointer border-0 bg-transparent" />
                        <Input value={notifyColor} onChange={(v) => set("tickets_notify_color", v || "#FFA500")} placeholder="#FFA500" />
                      </div>
                    </Field>
                  </div>
                  <Field label="Beschreibung"><Textarea value={s.tickets_notify_desc ?? ""} onChange={(v) => set("tickets_notify_desc", v || null)} placeholder="Beschreibung..." /></Field>
                </div>
              )}
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">CLOSE-REQUEST</div>
            <Card>
              <Toggle label="Close-Request aktivieren" checked={s.tickets_closereq_enabled ?? false} onChange={(v: boolean) => set("tickets_closereq_enabled", v)} />
              {s.tickets_closereq_enabled && (
                <div className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Emoji 1"><Input value={s.tickets_closereq_emoji1 ?? "🔒"} onChange={(v) => set("tickets_closereq_emoji1", v || null)} placeholder="🔒" /></Field>
                    <Field label="Emoji 2"><Input value={s.tickets_closereq_emoji2 ?? "⭐"} onChange={(v) => set("tickets_closereq_emoji2", v || "⭐")} placeholder="⭐" /></Field>
                    <Field label="Titel"><Input value={s.tickets_closereq_title ?? "Close Request"} onChange={(v) => set("tickets_closereq_title", v)} placeholder="Close Request" /></Field>
                  </div>
                  <Field label="Text"><Textarea value={s.tickets_closereq_text ?? ""} onChange={(v) => set("tickets_closereq_text", v || null)} placeholder="Text..." /></Field>
                  <Field label="Footer"><Input value={s.tickets_closereq_footer ?? ""} onChange={(v) => set("tickets_closereq_footer", v || null)} placeholder="Footer..." /></Field>
                </div>
              )}
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">FEEDBACK</div>
            <Card>
              <Toggle label="Feedback aktivieren" checked={s.tickets_feedback_enabled ?? false} onChange={(v: boolean) => set("tickets_feedback_enabled", v)} />
              {s.tickets_feedback_enabled && (
                <div className="mt-4 space-y-3">
                  <Field label="Titel"><Input value={s.tickets_feedback_title ?? "Ein neues Feedback ist eingegangen"} onChange={(v) => set("tickets_feedback_title", v)} placeholder="Ein neues Feedback..." /></Field>
                  <div className="flex gap-2 items-center">
                    <label className="text-sm text-white shrink-0">Farbe</label>
                    <input type="color" value={feedbackColor} onChange={(e) => set("tickets_feedback_color", e.target.value)} className="w-8 h-8 rounded cursor-pointer border-0 bg-transparent" />
                    <Input value={feedbackColor} onChange={(v) => set("tickets_feedback_color", v || "#FFD700")} placeholder="#FFD700" />
                  </div>
                  <Field label="Footer"><Input value={s.tickets_feedback_footer ?? "Vielen Dank für dein Feedback!"} onChange={(v) => set("tickets_feedback_footer", v)} placeholder="Vielen Dank..." /></Field>
                </div>
              )}
            </Card>
          </>
        )}

        {/* ── SLASH-CMDS SUB-TAB ── */}
        {subTab === "cmds" && (
          <>
            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3">SLASH-COMMANDS BERECHTIGUNG</div>
            <Card>
              <p className="text-xs text-[#8e8ea0] mb-3">
                Welche Rolle darf alle Ticket-Commands nutzen?<br />
                Leer lassen = nur Admins (manage_channels).
              </p>
              <Field label="Erlaubte Rolle (alle Commands)">
                <Input value={String(s.tickets_slash_role ?? "")} onChange={(v) => set("tickets_slash_role", v || null)} placeholder="Rollen-ID" />
              </Field>
            </Card>

            <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3 mt-5">SLASH-COMMANDS ÜBERSICHT</div>
            <Card>
              <div className="space-y-2">
                {[
                  { cmd: "/add-ticket",    usage: "/add-ticket @User",    desc: "Fügt einen User zum Ticket hinzu." },
                  { cmd: "/ticket-remove", usage: "/ticket-remove @User", desc: "Entfernt einen User aus dem Ticket." },
                  { cmd: "/rename",        usage: "/rename [neuer-name]", desc: "Benennt den Ticket-Kanal um." },
                  { cmd: "/close",         usage: "/close",               desc: "Schließt das aktuelle Ticket." },
                  { cmd: "/closerequest",  usage: "/closerequest",        desc: "Sendet eine Schließungsanfrage." },
                  { cmd: "/autoclose",     usage: "/autoclose",           desc: "Schließt Ticket automatisch in 24h." },
                  { cmd: "/claimstats",    usage: "/claimstats [@User]",  desc: "Zeigt Claim-Statistiken an." },
                ].map(({ cmd, usage, desc }) => (
                  <div key={cmd} className="bg-[#111] rounded-lg px-3 py-2 border border-[#2a2a2a] flex items-start justify-between gap-3">
                    <div>
                      <code className="text-[#5865F2] font-mono text-xs font-bold">{cmd}</code>
                      <p className="text-[10px] text-[#8e8ea0] mt-0.5">{desc}</p>
                    </div>
                    <span className="text-[10px] text-[#8e8ea0] font-mono shrink-0">{usage}</span>
                  </div>
                ))}
              </div>
            </Card>
            <Card>
              <h3 className="font-semibold mb-2 text-sm">Panel wird automatisch gesendet</h3>
              <p className="text-xs text-[#8e8ea0]">Wenn du den Panel-Kanal einträgst und speicherst, sendet der Bot automatisch das Ticket-Panel in diesen Kanal.</p>
            </Card>
          </>
        )}

        {/* Save */}
        <div className="flex gap-3 mt-4">
          <button onClick={save} disabled={saving}
            className="flex-1 flex items-center justify-center gap-2 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold px-6 py-2 rounded-lg transition-colors text-sm">
            💾 {saving ? "Speichert..." : "Save"}
          </button>
        </div>
      </div>

      {/* ── RIGHT: LIVE PREVIEW (sticky header) ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        {/* Sticky Preview Header */}
        <div className="flex-shrink-0 px-4 pt-4 pb-3 border-b border-[#1f1f1f] bg-[#111111]">
          <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-2 flex items-center gap-2">
            <span>Live Previews</span>
            {previewTab === "ticket" && expandedCat !== null && cats[expandedCat] && (
              <span className="text-[#5865F2] normal-case font-semibold">— {cats[expandedCat].emoji} {cats[expandedCat].name}</span>
            )}
          </div>
          <div className="flex flex-wrap gap-1 bg-[#0D0D0D] p-1 rounded-lg w-fit">
            {(["panel", "ticket"] as const).map((t) => (
              <button key={t} type="button" onClick={() => setPreviewTab(t)}
                className={`px-3 py-1.5 text-xs rounded-md transition-colors ${previewTab === t ? "bg-[#5865F2] text-white font-semibold" : "text-[#8e8ea0] hover:text-white"}`}>
                {t === "panel" ? "Panel" : "Ticket"}
              </button>
            ))}
          </div>
        </div>

        {/* Scrollable preview content */}
        <div className="flex-1 overflow-y-auto p-4">

        {previewTab === "panel" && (
          <div className="max-w-md">
            <div className="flex gap-3">
              <div className="w-9 h-9 rounded-full bg-[#5865F2] flex-shrink-0 flex items-center justify-center text-sm font-bold">🤖</div>
              <div className="flex-1">
                <div className="text-xs text-[#8e8ea0] mb-1">
                  <span className="text-white font-semibold mr-1">AIO Bot</span>
                  <span className="text-[#5865F2] text-[10px] border border-[#5865F2] rounded px-1 mr-1">BOT</span>
                  Heute um 20:00
                </div>
                <div className="rounded-md overflow-hidden" style={{ borderLeft: `4px solid ${panelColor}`, background: "#2b2d31" }}>
                  <div className="p-4">
                    <div className="flex justify-between items-start">
                      <div className="flex-1">
                        <div className="font-semibold text-white text-sm mb-1">{s.tickets_panel_title ?? "Ticket-System"}</div>
                        <div className="text-xs text-[#b9bbbe] whitespace-pre-wrap">{s.tickets_panel_desc ?? "Wähle eine Kategorie für dein Anliegen:"}</div>
                      </div>
                      {s.tickets_thumbnail && (
                        <img src={s.tickets_thumbnail} alt="" className="w-12 h-12 rounded object-cover ml-3 flex-shrink-0" onError={(e) => (e.currentTarget.style.display = "none")} />
                      )}
                    </div>
                    {cats.length > 0 && (
                      <div className="mt-3 space-y-1">
                        {cats.map((cat, i) => (
                          <div key={i} className="bg-[#1e1f22] rounded px-3 py-1.5 text-xs text-white flex items-center gap-2">
                            <span>{cat.emoji}</span>
                            <span>{cat.name || "Kategorie"}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    {s.tickets_panel_footer && (
                      <div className="text-[#8e8ea0] text-[10px] mt-3 border-t border-[#3f4147] pt-2">{s.tickets_panel_footer}</div>
                    )}
                  </div>
                </div>
                {/* Bild URL — erscheint unter dem Embed (wie Discord set_image) */}
                {s.tickets_panel_image && (
                  <div className="mt-1 rounded-lg overflow-hidden" style={{ maxWidth: "432px" }}>
                    <img
                      src={s.tickets_panel_image}
                      alt="Panel Bild"
                      className="w-full object-cover rounded-lg"
                      style={{ maxHeight: "200px" }}
                      onError={(e) => { (e.currentTarget.parentElement as HTMLElement).style.display = "none"; }}
                    />
                  </div>
                )}
                {s.tickets_warning && (
                  <div className="mt-1 text-xs text-[#8e8ea0]">{s.tickets_warning}</div>
                )}
              </div>
            </div>
          </div>
        )}

        {previewTab === "ticket" && (() => {
          // Aktive Kategorie (aufgeklappt) oder erste Kategorie als Fallback
          const previewCat = expandedCat !== null ? cats[expandedCat] : cats[0];
          const pvTitle  = previewCat?.embed_title || s.tickets_embed_title || "Ticket erstellt";
          const pvDesc   = previewCat?.embed_desc  || s.tickets_embed_desc  || "Willkommen in deinem Ticket!";
          const pvColorRaw = previewCat?.embed_color || embedColor;
          const pvColor  = pvColorRaw.startsWith("#") ? pvColorRaw : `#${pvColorRaw}`;
          const catEmoji  = s.tickets_cat_emoji  ?? "📋";
          const userEmoji = s.tickets_user_emoji ?? "👤";
          return (
            <div className="max-w-md">
              {/* Kategorie-Tabs wenn mehrere vorhanden */}
              {cats.length > 1 && (
                <div className="flex gap-1 flex-wrap mb-3">
                  {cats.map((cat, i) => (
                    <button key={i} type="button"
                      onClick={() => { setExpandedCat(i); setPreviewTab("ticket"); }}
                      className={`px-2 py-1 text-xs rounded transition-colors ${expandedCat === i ? "bg-[#5865F2] text-white" : "bg-[#1f1f1f] text-[#8e8ea0] hover:text-white border border-[#2a2a2a]"}`}>
                      {cat.emoji} {cat.name || `Kat. ${i + 1}`}
                    </button>
                  ))}
                </div>
              )}
              <div className="flex gap-3">
                <div className="w-9 h-9 rounded-full bg-[#5865F2] flex-shrink-0 flex items-center justify-center text-sm font-bold">🤖</div>
                <div className="flex-1">
                  <div className="text-xs text-[#8e8ea0] mb-1">
                    <span className="text-white font-semibold mr-1">AIO Bot</span>
                    <span className="text-[#5865F2] text-[10px] border border-[#5865F2] rounded px-1 mr-1">BOT</span>
                    Heute um 20:00
                  </div>
                  <div className="rounded-md overflow-hidden" style={{ borderLeft: `4px solid ${pvColor}`, background: "#2b2d31" }}>
                    <div className="p-4">
                      <div className="font-semibold text-white text-sm mb-2">{pvTitle}</div>
                      <div className="text-xs text-[#b9bbbe] mb-3 whitespace-pre-wrap">{pvDesc}</div>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="bg-[#1e1f22] rounded p-2">
                          <div className="text-[10px] text-[#8e8ea0] font-bold">{catEmoji} Kategorie</div>
                          <div className="text-xs text-white mt-0.5">{previewCat?.name || "Support"}</div>
                        </div>
                        <div className="bg-[#1e1f22] rounded p-2">
                          <div className="text-[10px] text-[#8e8ea0] font-bold">{userEmoji} User</div>
                          <div className="text-xs text-white mt-0.5">@BeispielUser</div>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="flex gap-2 mt-2">
                    <div className="bg-[#ed4245] text-white text-xs px-3 py-1.5 rounded flex items-center gap-1 cursor-default">
                      <span>{s.tickets_close_emoji ?? "🔒"}</span> Close
                    </div>
                    <div className="bg-[#5865F2] text-white text-xs px-3 py-1.5 rounded flex items-center gap-1 cursor-default">
                      <span>{s.tickets_claim_emoji ?? "🎧"}</span> Claim
                    </div>
                    <div className="bg-[#3f4147] text-white text-xs px-3 py-1.5 rounded flex items-center gap-1 cursor-default">
                      <span>{s.tickets_unclaim_emoji ?? "🔓"}</span> Unclaim
                    </div>
                  </div>
                </div>
              </div>
            </div>
          );
        })()}
        </div>{/* end scrollable content */}
      </div>{/* end right panel */}
    </div>
  );
}

function LevelsTab({ settings, set }: any) {
  return (
    <div>
      <SectionTitle>Level-System</SectionTitle>
      <Card>
        <Toggle label="Level-System aktivieren" checked={settings.levels_enabled ?? false} onChange={(v: boolean) => set("levels_enabled", v)} />
        {settings.levels_enabled && (
          <div className="mt-4 space-y-3">
            <Field label="Level-Up Kanal-ID" hint="Leer lassen = im selben Kanal"><input type="text" placeholder="Channel-ID" value={settings.levels_channel ?? ""} onChange={(e) => set("levels_channel", e.target.value || null)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" /></Field>
            <Field label="Level-Up Nachricht" hint="Variablen: {user.mention}, {level}"><input type="text" placeholder="{user.mention} hat Level {level} erreicht!" value={settings.levels_message ?? ""} onChange={(e) => set("levels_message", e.target.value)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" /></Field>
            <div className="grid grid-cols-2 gap-4">
              <Field label="XP pro Nachricht"><input type="number" min={1} max={100} value={settings.xp_per_message ?? 10} onChange={(e) => set("xp_per_message", Number(e.target.value))} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" /></Field>
              <Field label="Cooldown (Sek.)"><input type="number" min={1} max={300} value={settings.xp_cooldown ?? 60} onChange={(e) => set("xp_cooldown", Number(e.target.value))} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" /></Field>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

const LOG_EVENTS = [
  "message_delete", "message_edit", "member_join", "member_leave",
  "member_ban", "member_unban", "role_create", "role_delete",
  "role_update", "channel_create", "channel_delete", "voice_join",
  "voice_leave", "invite_create", "invite_delete", "nickname_change",
];

function LogsTab({ settings, set }: any) {
  const events = settings.log_events ?? {};
  function toggleEvent(key: string) { set("log_events", { ...events, [key]: !events[key] }); }
  return (
    <div>
      <SectionTitle>Server-Logs</SectionTitle>
      <Card><Field label="Log-Kanal ID"><input type="text" placeholder="Channel-ID" value={settings.log_channel ?? ""} onChange={(e) => set("log_channel", e.target.value || null)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none" /></Field></Card>
      <Card>
        <h3 className="font-semibold mb-4">Log-Events</h3>
        <div className="grid grid-cols-2 gap-2">
          {LOG_EVENTS.map((ev) => (
            <label key={ev} className="flex items-center gap-2 cursor-pointer">
              <input type="checkbox" checked={events[ev] ?? false} onChange={() => toggleEvent(ev)} className="w-4 h-4 accent-[#5865F2]" />
              <span className="text-sm text-[#8e8ea0]">{ev.replace(/_/g, " ")}</span>
            </label>
          ))}
        </div>
      </Card>
    </div>
  );
}

function StatusTab({ settings, set }: any) {
  const rotation: any[] = settings.status_rotation ?? [];
  function addEntry() { set("status_rotation", [...rotation, { type: "playing", name: "AIO Bot", status: "online" }]); }
  function updateEntry(i: number, key: string, value: string) { set("status_rotation", rotation.map((e, idx) => idx === i ? { ...e, [key]: value } : e)); }
  function removeEntry(i: number) { set("status_rotation", rotation.filter((_, idx) => idx !== i)); }

  return (
    <div>
      <SectionTitle>Bot-Status Manager</SectionTitle>
      <Card>
        <Toggle label="Status-Rotation aktivieren" checked={settings.status_enabled ?? false} onChange={(v: boolean) => set("status_enabled", v)} />
        {settings.status_enabled && (
          <Field label="Rotations-Intervall (Sek.)" hint="Wie oft der Status wechselt">
            <input type="number" min={10} max={3600} value={settings.status_rotation_interval ?? 60} onChange={(e) => set("status_rotation_interval", Number(e.target.value))} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2.5 w-full text-white text-sm focus:border-[#5865F2] outline-none mt-2" />
          </Field>
        )}
      </Card>
      {rotation.map((entry, i) => (
        <Card key={i}>
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-medium text-[#8e8ea0]">Status #{i + 1}</span>
            <button onClick={() => removeEntry(i)} className="text-[#ed4245] hover:text-red-300 text-sm">Entfernen</button>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div><label className="text-xs text-[#8e8ea0] mb-1 block">Typ</label><select value={entry.type} onChange={(e) => updateEntry(i, "type", e.target.value)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm"><option value="playing">Spielt</option><option value="watching">Schaut</option><option value="listening">Hört</option><option value="streaming">Streamt</option></select></div>
            <div><label className="text-xs text-[#8e8ea0] mb-1 block">Name</label><input type="text" value={entry.name} onChange={(e) => updateEntry(i, "name", e.target.value)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm" /></div>
            <div><label className="text-xs text-[#8e8ea0] mb-1 block">Online-Status</label><select value={entry.status} onChange={(e) => updateEntry(i, "status", e.target.value)} className="bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg p-2 w-full text-white text-sm"><option value="online">Online</option><option value="idle">Abwesend</option><option value="dnd">Bitte nicht stören</option><option value="invisible">Unsichtbar</option></select></div>
          </div>
        </Card>
      ))}
      <button onClick={addEntry} className="w-full border border-dashed border-[#2a2a2a] hover:border-[#5865F2] hover:text-[#5865F2] text-[#8e8ea0] rounded-xl py-3 text-sm transition-colors">+ Status hinzufügen</button>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// DM BEI JOIN TAB
// ─────────────────────────────────────────────────────────────────────────────
function DmJoinTab({ guild, settings, set, save, saving }: any) {
  const s = settings;
  const colorHex = s.dm_join_color || "#5865F2";
  let colorInt = 0x5865F2;
  try { colorInt = parseInt(colorHex.replace("#",""), 16); } catch {}

  const previewTitle = (s.dm_join_emoji_welcome || "👋") + " " +
    (s.dm_join_title || "Willkommen auf {server}!")
      .replace("{server}", guild.name).replace("{user}", "Neuer User");
  const previewDesc = (s.dm_join_message || "Hey {user}, willkommen auf **{server}**! 🎉")
    .replace("{user}", "Neuer User").replace("{server}", guild.name).replace("{memberCount}", "42");
  const previewFooter = (s.dm_join_footer || guild.name)
    .replace("{server}", guild.name).replace("{user}", "Neuer User");

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f] space-y-5" style={{ width: "520px", minWidth: "520px" }}>
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-bold text-white text-sm tracking-wide">DM BEI JOIN</h2>
            <p className="text-xs text-[#8e8ea0] mt-0.5">Sendet beim Beitritt automatisch eine DM</p>
          </div>
          <Toggle label="DM bei Join aktivieren" checked={!!s.dm_join_enabled} onChange={(v: boolean) => set("dm_join_enabled", v)} />
        </div>

        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Inhalt</p>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">DM Titel <span className="text-[#555] font-normal">{"{user}"} {"{server}"}</span></label>
            <input value={s.dm_join_title ?? ""} onChange={e => set("dm_join_title", e.target.value || null)} placeholder="Willkommen auf {server}!" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">DM Nachricht <span className="text-[#555] font-normal">{"{user}"} {"{server}"} {"{memberCount}"}</span></label>
            <textarea value={s.dm_join_message ?? ""} onChange={e => set("dm_join_message", e.target.value || null)} rows={4} placeholder={"Hey {user}, willkommen auf **{server}**! 🎉"} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none resize-none" />
          </div>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">DM Banner / Bild URL</label>
            <input value={s.dm_join_banner_url ?? ""} onChange={e => set("dm_join_banner_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Thumbnail URL <span className="text-[#555]">(leer = Server-Icon)</span></label>
            <input value={s.dm_join_thumbnail_url ?? ""} onChange={e => set("dm_join_thumbnail_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Farbe</label>
            <div className="flex gap-2 items-center">
              <input type="color" value={colorHex} onChange={e => set("dm_join_color", e.target.value)} className="w-9 h-9 rounded cursor-pointer border-none bg-transparent" />
              <input value={colorHex} onChange={e => set("dm_join_color", e.target.value)} placeholder="#5865F2" className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
            </div>
          </div>

          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Footer Text <span className="text-[#555]">(leer = Server-Name)</span></label>
            <input value={s.dm_join_footer ?? ""} onChange={e => set("dm_join_footer", e.target.value || null)} placeholder={guild.name} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
        </div>

        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-3 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Emojis</p>
          <div className="grid grid-cols-3 gap-3">
            {[
              ["Willkommen", "dm_join_emoji_welcome", "👋"],
              ["Server", "dm_join_emoji_server", "🏠"],
              ["Mitglieder", "dm_join_emoji_members", "👥"],
            ].map(([label, key, def]) => (
              <div key={key}>
                <label className="text-xs text-[#8e8ea0] mb-1 block">{label}</label>
                <input value={(s as any)[key] ?? def} onChange={e => set(key, e.target.value || def)} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-2 py-2 text-white text-sm text-center focus:border-[#5865F2] outline-none" />
              </div>
            ))}
          </div>
        </div>

        <button onClick={save} disabled={saving} className="w-full bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
          {saving ? "Speichert..." : "Speichern"}
        </button>
      </div>

      {/* ── RIGHT: Live Preview ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        <div className="flex-shrink-0 px-4 pt-4 pb-3 border-b border-[#1f1f1f]">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest">Live Previews</p>
          <p className="text-xs text-[#555] mt-0.5">So sieht die DM in Discord aus</p>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {/* Discord DM Preview */}
          <div className="bg-[#313338] rounded-lg p-4 max-w-md">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
              <div><span className="text-white text-sm font-semibold">Bot</span><span className="text-xs text-[#8e8ea0] ml-2">Heute</span></div>
            </div>
            <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid #${colorInt.toString(16).padStart(6,"0")}`, background: "#2b2d31" }}>
              <div className="p-3">
                <div className="flex justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="font-semibold text-white text-sm mb-1">{previewTitle}</div>
                    <div className="text-[#dbdee1] text-xs leading-relaxed whitespace-pre-wrap">{previewDesc}</div>
                  </div>
                  {s.dm_join_thumbnail_url ? (
                    <img src={s.dm_join_thumbnail_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-14 h-14 rounded object-cover flex-shrink-0" />
                  ) : guild.icon ? (
                    <img src={`https://cdn.discordapp.com/icons/${guild.id}/${guild.icon}.png`} alt="" className="w-14 h-14 rounded object-cover flex-shrink-0" />
                  ) : null}
                </div>

                {/* Felder */}
                <div className="grid grid-cols-2 gap-2 mt-3">
                  <div>
                    <div className="text-white text-xs font-semibold">{s.dm_join_emoji_server || "🏠"} Server</div>
                    <div className="text-[#dbdee1] text-xs">{guild.name}</div>
                  </div>
                  <div>
                    <div className="text-white text-xs font-semibold">{s.dm_join_emoji_members || "👥"} Mitglieder</div>
                    <div className="text-[#dbdee1] text-xs">42</div>
                  </div>
                </div>

                {s.dm_join_banner_url && (
                  <img src={s.dm_join_banner_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-full rounded mt-2 max-h-48 object-cover" />
                )}

                <div className="text-[#8e8ea0] text-xs mt-2 pt-2 border-t border-[#3f4147]">{previewFooter}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// BOT EINSTELLUNGEN TAB
// ─────────────────────────────────────────────────────────────────────────────
const STATUS_OPTIONS = [
  { value: "online",    label: "🟢 Online",     color: "#3ba55c" },
  { value: "idle",      label: "🌙 Abwesend",   color: "#faa61a" },
  { value: "dnd",       label: "🔴 Bitte nicht stören", color: "#ed4245" },
  { value: "invisible", label: "⚫ Unsichtbar", color: "#747f8d" },
];
const EMBED_MODES   = [{ value: "components_v2", label: "Components v2 (Modern)" }, { value: "classic", label: "Classic Embeds" }];
const BOT_LANGUAGES = [{ value: "de", label: "🇩🇪 Deutsch" }, { value: "en", label: "🇬🇧 English" }];

interface BotInfo {
  alive: boolean; pid: number | null; token_masked: string;
  bot_user: { id: string; username: string; discriminator: string; avatar_url: string | null } | null;
  intents: { presence: boolean; server_members: boolean; message_content: boolean };
}

function BotSettingsTab({ guild, settings, set, save, saving }: any) {
  const s = settings;
  const guildId = guild.id;

  const [botData, setBotData]     = useState<any>(null);
  const [loading, setLoading]     = useState(true);
  const [actionMsg, setActionMsg] = useState<string>("");
  const [actionErr, setActionErr] = useState<string>("");

  // Lokale Aktivitäts-Felder
  const [actType, setActType] = useState("playing");
  const [actText, setActText] = useState("");
  const [autoRestart, setAutoRestart] = useState(true);
  const [savingAct, setSavingAct] = useState(false);

  function msg(m: string, isErr = false) {
    if (isErr) { setActionErr(m); setActionMsg(""); }
    else        { setActionMsg(m); setActionErr(""); }
    setTimeout(() => { setActionMsg(""); setActionErr(""); }, 4000);
  }

  // Bot-Info via /bots/by-guild laden
  useEffect(() => {
    setLoading(true);
    fetch(`/api/backend/bots/by-guild/${guildId}`, { cache: "no-store" })
      .then(r => r.ok ? r.json() : null)
      .then(d => {
        if (d) {
          setBotData(d);
          setActType(d.activity_type || "playing");
          setActText(d.activity_text || "");
          setAutoRestart(d.auto_restart !== false);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [guildId]);

  async function saveActivity() {
    if (!botData?.id) return msg("Bot-ID nicht verfügbar.", true);
    setSavingAct(true);
    const res = await fetch(`/api/backend/bots/${botData.id}/settings`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ activity_type: actType, activity_text: actText, auto_restart: autoRestart }),
    });
    setSavingAct(false);
    if (res.ok) msg("Aktivität gespeichert — Bot wird neu gestartet falls online.");
    else { const d = await res.json().catch(() => ({})); msg(d.detail || "Fehler beim Speichern.", true); }
  }

  async function doRestart() {
    if (!botData?.id) return msg("Bot-ID nicht verfügbar.", true);
    if (!confirm("Bot wirklich neu starten?")) return;
    const res = await fetch(`/api/backend/bots/${botData.id}/restart`, { method: "POST" });
    if (res.ok) { msg("Neustart angefordert — Bot startet in ~5s neu."); setTimeout(() => window.location.reload(), 6000); }
    else msg("Neustart fehlgeschlagen.", true);
  }

  async function doStop() {
    if (!botData?.id) return msg("Bot-ID nicht verfügbar.", true);
    if (!confirm("Bot wirklich stoppen?")) return;
    const res = await fetch(`/api/backend/bots/${botData.id}/stop`, { method: "POST" });
    if (res.ok) msg("Stopp-Befehl gesendet.");
    else msg("Stopp fehlgeschlagen.", true);
  }

  const isOnline = botData?.status === "online";

  const intentList = [
    { key: "presence",        label: "Presence Intent",       desc: "Online-Status, Aktivitäten" },
    { key: "server_members",  label: "Server Members Intent", desc: "Mitglieder-Joins/-Leaves" },
    { key: "message_content", label: "Message Content Intent",desc: "Nachrichteninhalte lesen" },
  ];

  const statusOpt = STATUS_OPTIONS.find(o => o.value === (s.bot_status || "online")) || STATUS_OPTIONS[0];

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT: Einstellungen ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f] space-y-5" style={{ width: "520px", minWidth: "520px" }}>
        <div>
          <h2 className="font-bold text-white text-sm tracking-wide">BOT EINSTELLUNGEN</h2>
          <p className="text-xs text-[#8e8ea0] mt-0.5">Bot für diesen Server konfigurieren</p>
        </div>

        {/* Bot-Profil */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323] space-y-3">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Bot-Profil</p>
          {loading ? (
            <div className="flex items-center gap-2 text-[#8e8ea0] text-sm">
              <div className="w-4 h-4 border-2 border-[#5865F2] border-t-transparent rounded-full animate-spin" />
              Lädt Bot-Daten...
            </div>
          ) : botData ? (
            <div className="flex items-center gap-3">
              {botData.bot_avatar
                ? <img src={botData.bot_avatar} alt="" className="w-14 h-14 rounded-full border-2 border-[#2a2a2a]" />
                : <div className="w-14 h-14 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-2xl font-bold">B</div>
              }
              <div>
                <p className="text-white font-bold text-base">{botData.bot_name || "Bot"}</p>
                {botData.bot_discord_id && <p className="text-xs text-[#8e8ea0] font-mono">ID: {botData.bot_discord_id}</p>}
                <div className="flex items-center gap-1.5 mt-1">
                  <span className={`w-2 h-2 rounded-full ${isOnline ? "bg-[#3ba55c]" : "bg-[#ed4245]"}`} />
                  <span className={`text-xs font-semibold ${isOnline ? "text-[#3ba55c]" : "text-[#ed4245]"}`}>
                    {isOnline ? "Online" : botData.status === "error" ? "Fehler" : "Offline"}
                  </span>
                  {botData.pid && <code className="text-xs text-[#555] font-mono ml-2">PID: {botData.pid}</code>}
                </div>
              </div>
            </div>
          ) : (
            <div className="text-sm text-[#8e8ea0]">
              Kein Bot für diesen Server gefunden.{" "}
              <a href="/dashboard/bots" className="text-[#5865F2] underline">Bot einrichten</a>
            </div>
          )}
        </div>

        {/* Aktivität */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323] space-y-3">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Bot-Aktivität</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Aktivitäts-Typ</label>
            <select value={actType} onChange={e => setActType(e.target.value)}
              className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none">
              <option value="playing">🎮 Spielt</option>
              <option value="watching">👀 Schaut</option>
              <option value="listening">🎵 Hört</option>
              <option value="streaming">📺 Streamt</option>
              <option value="competing">🏆 Nimmt teil an</option>
            </select>
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Aktivitäts-Text</label>
            <input value={actText} onChange={e => setActText(e.target.value)}
              placeholder="z.B. Discord | /help"
              className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
        </div>

        {/* Auto-Restart */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323]">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Auto-Restart</p>
              <p className="text-xs text-[#555] mt-0.5">Bot startet nach Absturz automatisch neu</p>
            </div>
            <button onClick={() => setAutoRestart(!autoRestart)}
              className={`relative w-12 h-6 rounded-full transition-colors ${autoRestart ? "bg-[#3ba55c]" : "bg-[#4e5058]"}`}>
              <span className={`absolute top-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${autoRestart ? "translate-x-6" : "translate-x-0.5"}`} />
            </button>
          </div>
        </div>

        {/* Bot-Status (Guild Settings) */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323] space-y-3">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Online-Status</p>
          <select value={s.bot_status || "online"} onChange={e => set("bot_status", e.target.value)}
            className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none">
            {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </div>

        {/* Weitere Einstellungen */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323] space-y-3">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Weitere Einstellungen</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed-Modus</label>
            <select value={s.embed_mode || "components_v2"} onChange={e => set("embed_mode", e.target.value)}
              className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none">
              {EMBED_MODES.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Bot-Sprache</label>
            <select value={s.bot_language || "de"} onChange={e => set("bot_language", e.target.value)}
              className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none">
              {BOT_LANGUAGES.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </div>
        </div>

        {/* Token (read-only, Änderung via /dashboard/bots) */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323] space-y-2">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Bot Token</p>
            <a href="/dashboard/bots"
              className="text-xs px-3 py-1 rounded-lg bg-[#5865F2]/15 text-[#5865F2] hover:bg-[#5865F2]/30 transition-colors font-semibold">
              ✏ Token ändern
            </a>
          </div>
          <input readOnly value={botData ? "••••••••••••••••••••" : "— Kein Token —"} type="text"
            className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm outline-none font-mono opacity-70" />
        </div>

        {/* Feedback */}
        {actionMsg && <div className="bg-[#3ba55c]/15 border border-[#3ba55c]/40 rounded-lg px-4 py-2.5 text-[#3ba55c] text-sm">{actionMsg}</div>}
        {actionErr && <div className="bg-[#ed4245]/15 border border-[#ed4245]/40 rounded-lg px-4 py-2.5 text-[#ed4245] text-sm">{actionErr}</div>}

        {/* Aktionen */}
        <div className="flex gap-3">
          <button onClick={() => { save(); }}  disabled={saving}
            className="flex-1 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
            {saving ? "Speichert..." : "💾 Einstellungen speichern"}
          </button>
          <button onClick={saveActivity} disabled={savingAct || !botData}
            className="flex-1 bg-[#2d7d46] hover:bg-[#276040] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
            {savingAct ? "Speichert..." : "⚡ Aktivität setzen"}
          </button>
        </div>

        {/* Steuerung */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#ed4245]/30 space-y-3">
          <p className="text-xs font-semibold text-[#ed4245] uppercase tracking-wider">⚠ Bot-Steuerung</p>
          <div className="flex gap-3">
            <button onClick={doRestart} disabled={!botData}
              className="flex-1 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-40 text-white font-semibold py-2 rounded-lg text-sm transition-colors">
              🔄 Neu starten
            </button>
            <button onClick={doStop} disabled={!botData}
              className="flex-1 bg-[#ed4245] hover:bg-[#c0392b] disabled:opacity-40 text-white font-semibold py-2 rounded-lg text-sm transition-colors">
              ⏹ Stoppen
            </button>
          </div>
        </div>
      </div>

      {/* ── RIGHT: Vorschau + Intents ── */}
      <div className="flex-1 flex flex-col overflow-y-auto p-6 gap-5 bg-[#111111]">
        {/* Bot-Vorschau */}
        <div>
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3">Bot Vorschau</p>
          <div className="bg-[#1e1f22] rounded-xl border border-[#2b2d31] overflow-hidden max-w-sm">
            <div className="h-20 bg-gradient-to-r from-[#5865F2] to-[#7289da]" />
            <div className="px-4 pb-4">
              <div className="flex items-end gap-3 -mt-8 mb-3">
                <div className="relative">
                  {botData?.bot_avatar
                    ? <img src={botData.bot_avatar} alt="" className="w-16 h-16 rounded-full border-4 border-[#1e1f22]" />
                    : <div className="w-16 h-16 rounded-full bg-[#5865F2] border-4 border-[#1e1f22] flex items-center justify-center text-white text-2xl font-bold">B</div>
                  }
                  <span className="absolute bottom-0.5 right-0.5 w-4 h-4 rounded-full border-2 border-[#1e1f22]"
                    style={{ background: statusOpt.color }} />
                </div>
              </div>
              <div>
                <div className="font-bold text-white text-lg leading-tight">
                  {loading ? "Lädt..." : (botData?.bot_name || "Bot")}
                </div>
                {botData?.bot_discord_id && <div className="text-[#8e8ea0] text-xs font-mono">ID: {botData.bot_discord_id}</div>}
                {actText && (
                  <div className="mt-1 text-xs text-[#8e8ea0]">
                    <span className="text-[#4e5058]">
                      {actType === "playing" ? "Spielt" : actType === "watching" ? "Schaut" : actType === "listening" ? "Hört" : actType === "streaming" ? "Streamt" : "Nimmt teil an"}
                    </span>{" "}
                    <span className="text-white">{actText}</span>
                  </div>
                )}
                <div className="mt-2 flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ background: statusOpt.color }} />
                  <span className="text-xs font-semibold" style={{ color: statusOpt.color }}>{statusOpt.label}</span>
                </div>
              </div>
              <div className="mt-3 pt-3 border-t border-[#2b2d31] text-xs text-[#8e8ea0]">
                <div className="flex items-center gap-2">
                  <span className="bg-[#5865F2] text-white text-[10px] px-1.5 py-0.5 rounded font-semibold">BOT</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Intent-Prüfung */}
        <div>
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-3">Intent-Status</p>
          <div className="bg-[#1a1a1a] rounded-xl border border-[#232323] divide-y divide-[#232323]">
            {intentList.map(intent => {
              const active = botData?.intents?.[intent.key as keyof typeof botData.intents];
              return (
                <div key={intent.key} className="flex items-center justify-between px-4 py-3">
                  <div>
                    <div className="text-sm text-white font-medium">{intent.label}</div>
                    <div className="text-xs text-[#8e8ea0]">{intent.desc}</div>
                  </div>
                  <div className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${
                    loading ? "bg-[#2b2d31] text-[#8e8ea0]"
                    : active ? "bg-[#3ba55c]/15 text-[#3ba55c]" : "bg-[#ed4245]/15 text-[#ed4245]"
                  }`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${loading ? "bg-[#8e8ea0]" : active ? "bg-[#3ba55c]" : "bg-[#ed4245]"}`} />
                    {loading ? "Prüfe..." : active ? "Aktiv" : "Inaktiv"}
                  </div>
                </div>
              );
            })}
            {!loading && botData?.intents && Object.values(botData.intents).every(Boolean) && (
              <div className="px-4 py-3 bg-[#3ba55c]/5 text-[#3ba55c] text-xs font-semibold flex items-center gap-2">
                <span>✅</span> Alle Intents sind aktiv
              </div>
            )}
          </div>
        </div>

        {/* Server-ID Info */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider mb-2">Server-ID</p>
          <code className="text-xs text-white font-mono">{guildId}</code>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// REACTION ROLES TAB
// ─────────────────────────────────────────────────────────────────────────────
const BUTTON_STYLES = [
  { value: "primary",   label: "Blau (Primary)",   discord: "#5865F2" },
  { value: "secondary", label: "Grau (Secondary)",  discord: "#4e5058" },
  { value: "success",   label: "Grün (Success)",    discord: "#2d7d46" },
  { value: "danger",    label: "Rot (Danger)",      discord: "#c0392b" },
];

interface RREntry { id?: number; role_id: string; emoji: string; button_text: string; button_style: string; sort_order: number; }

function ReactionRolesTab({ guild, settings, set, save, saving }: any) {
  const s = settings;
  const guildId = guild.id;

  const [entries, setEntries] = useState<RREntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [sendingPanel, setSendingPanel] = useState(false);

  const colorHex  = s.rr_embed_color  || "#5865F2";
  const embedTitle = s.rr_embed_title || "🎭 Rollen-Auswahl";
  const embedDesc  = s.rr_embed_desc  || "Klicke auf einen Button um dir eine Rolle zu geben oder zu entfernen.";
  const footer     = s.rr_footer      || "";

  let colorInt = 0x5865F2;
  try { colorInt = parseInt(colorHex.replace("#",""), 16); } catch {}
  const borderColor = `#${colorInt.toString(16).padStart(6,"0")}`;

  // Einträge laden
  useEffect(() => {
    setLoading(true);
    fetch(`/api/backend/guild/${guildId}/reaction-roles`, { cache: "no-store" })
      .then(r => r.ok ? r.json() : [])
      .then(data => { setEntries(data); setLoading(false); })
      .catch(() => setLoading(false));
  }, [guildId]);

  function updateEntry(i: number, k: keyof RREntry, v: string) {
    setEntries(prev => prev.map((e, idx) => idx === i ? { ...e, [k]: v } : e));
  }

  function addEntry() {
    setEntries(prev => [...prev, { role_id: "", emoji: "", button_text: "", button_style: "primary", sort_order: prev.length }]);
  }

  async function removeEntry(i: number) {
    const e = entries[i];
    if (e.id) {
      await fetch(`/api/backend/guild/${guildId}/reaction-roles/${e.id}`, { method: "DELETE" });
    }
    setEntries(prev => prev.filter((_, idx) => idx !== i));
  }

  async function saveEntries(): Promise<boolean> {
    for (let i = 0; i < entries.length; i++) {
      const e = entries[i];
      if (!e.role_id) continue;
      if (e.id) {
        const res = await fetch(`/api/backend/guild/${guildId}/reaction-roles/${e.id}`, {
          method: "PATCH", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...e, sort_order: i }),
        });
        if (!res.ok) { alert("Fehler beim Aktualisieren von Rolle #" + (i + 1)); return false; }
      } else {
        const res = await fetch(`/api/backend/guild/${guildId}/reaction-roles`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...e, sort_order: i }),
        });
        if (!res.ok) { alert("Fehler beim Speichern von Rolle #" + (i + 1) + ": " + (await res.text())); return false; }
        const d = await res.json();
        setEntries(prev => prev.map((x, idx) => idx === i ? { ...x, id: d.id } : x));
      }
    }
    save();
    return true;
  }

  async function sendPanel() {
    setSendingPanel(true);
    try {
      const ok = await saveEntries();
      if (!ok) { setSendingPanel(false); return; }
      // Kurz warten damit DB-Commit abgeschlossen ist
      await new Promise(r => setTimeout(r, 400));
      const res = await fetch(`/api/backend/guild/${guildId}/reaction-roles/send-panel`, { method: "POST" });
      if (!res.ok) {
        const d = await res.json().catch(() => ({} as any));
        alert("Panel-Fehler: " + (d.detail || res.status));
      } else {
        alert("Panel erfolgreich gesendet!");
      }
    } catch (e: any) {
      alert("Netzwerkfehler: " + e.message);
    } finally {
      setSendingPanel(false);
    }
  }

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f] space-y-5" style={{ width: "540px", minWidth: "540px" }}>
        <div>
          <h2 className="font-bold text-white text-sm tracking-wide">REACTION ROLES</h2>
          <p className="text-xs text-[#8e8ea0] mt-0.5">Button-Panel das Rollen gibt/entfernt</p>
        </div>

        {/* Panel-Kanal + Toggle */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Einstellungen</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Panel-Kanal ID</label>
            <input value={s.rr_channel ?? ""} onChange={e => set("rr_channel", e.target.value || null)} placeholder="Kanal-ID" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm text-white">Buttons statt Reaktionen</div>
              <div className="text-xs text-[#8e8ea0]">Interaktive Buttons verwenden</div>
            </div>
            <Toggle label="" checked={s.rr_use_buttons !== false} onChange={(v: boolean) => set("rr_use_buttons", v)} />
          </div>
        </div>

        {/* Embed-Konfiguration */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Embed-Konfiguration</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Titel</label>
            <input value={s.rr_embed_title ?? ""} onChange={e => set("rr_embed_title", e.target.value || null)} placeholder="🎭 Rollen-Auswahl" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Beschreibung</label>
            <textarea value={s.rr_embed_desc ?? ""} onChange={e => set("rr_embed_desc", e.target.value || null)} rows={3} placeholder="Klicke auf einen Button um dir eine Rolle zu geben..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none resize-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Farbe</label>
            <div className="flex gap-2 items-center">
              <input type="color" value={colorHex} onChange={e => set("rr_embed_color", e.target.value)} className="w-9 h-9 rounded cursor-pointer border-none bg-transparent" />
              <input value={colorHex} onChange={e => set("rr_embed_color", e.target.value)} placeholder="#5865F2" className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
            </div>
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Footer Text</label>
            <input value={s.rr_footer ?? ""} onChange={e => set("rr_footer", e.target.value || null)} placeholder={guild.name} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Banner URL</label>
            <input value={s.rr_banner_url ?? ""} onChange={e => set("rr_banner_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Thumbnail URL</label>
            <input value={s.rr_thumbnail_url ?? ""} onChange={e => set("rr_thumbnail_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
        </div>

        {/* Rollen-Zuordnung */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-3 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Rollen-Zuordnung</p>
          {loading ? (
            <p className="text-xs text-[#8e8ea0]">Lade...</p>
          ) : (
            <>
              {entries.map((e, i) => (
                <div key={i} className="bg-[#111] border border-[#2a2a2a] rounded-xl p-3 space-y-2">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-semibold text-[#8e8ea0] uppercase">Rolle #{i + 1}</span>
                    <button onClick={() => removeEntry(i)} className="text-[#ed4245] hover:text-red-400 text-xs px-2 py-1 rounded hover:bg-[#ed4245]/10 transition-colors">🗑</button>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-xs text-[#8e8ea0] mb-1 block">Button-Text</label>
                      <input value={e.button_text} onChange={ev => updateEntry(i, "button_text", ev.target.value)} placeholder="Button-Text" className="w-full bg-[#161616] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none" />
                    </div>
                    <div>
                      <label className="text-xs text-[#8e8ea0] mb-1 block">Button-Style</label>
                      <select value={e.button_style} onChange={ev => updateEntry(i, "button_style", ev.target.value)} className="w-full bg-[#161616] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none">
                        {BUTTON_STYLES.map(bs => <option key={bs.value} value={bs.value}>{bs.label}</option>)}
                      </select>
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-xs text-[#8e8ea0] mb-1 block">Button-Emoji <span className="text-[#555]">(optional)</span></label>
                      <input value={e.emoji} onChange={ev => updateEntry(i, "emoji", ev.target.value)} placeholder="😀" className="w-full bg-[#161616] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none text-center" />
                    </div>
                    <div>
                      <label className="text-xs text-[#8e8ea0] mb-1 block">Rollen-ID</label>
                      <input value={e.role_id} onChange={ev => updateEntry(i, "role_id", ev.target.value)} placeholder="12345678901234567" className="w-full bg-[#161616] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none font-mono" />
                    </div>
                  </div>
                </div>
              ))}
              <button onClick={addEntry} className="w-full border border-dashed border-[#2a2a2a] hover:border-[#5865F2] hover:text-[#5865F2] text-[#8e8ea0] rounded-xl py-2.5 text-xs transition-colors">+ Rolle hinzufügen</button>
            </>
          )}
        </div>

        {/* Buttons */}
        <div className="flex gap-3">
          <button onClick={saveEntries} disabled={saving} className="flex-1 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">{saving ? "Speichert..." : "Speichern"}</button>
        </div>
        <button onClick={sendPanel} disabled={sendingPanel || !s.rr_channel} className="w-full bg-[#2d7d46] hover:bg-[#276040] disabled:opacity-40 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
          {sendingPanel ? "Sende..." : "📤 Panel senden / aktualisieren (/rr-panel)"}
        </button>
      </div>

      {/* ── RIGHT: Live Preview ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        <div className="flex-shrink-0 px-4 pt-4 pb-3 border-b border-[#1f1f1f]">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest">Live Previews</p>
          <p className="text-xs text-[#555] mt-0.5">So sieht das Panel in Discord aus</p>
        </div>
        <div className="flex-1 overflow-y-auto p-6">
          <div className="bg-[#313338] rounded-lg p-4 max-w-md">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
              <span className="text-white text-sm font-semibold">Bot</span>
            </div>
            <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
              <div className="p-3 space-y-2">
                <div className="flex justify-between items-start gap-2">
                  <div>
                    <div className="font-semibold text-white text-sm">{embedTitle}</div>
                    <div className="text-[#dbdee1] text-xs mt-1 leading-relaxed">{embedDesc}</div>
                  </div>
                  {s.rr_thumbnail_url && <img src={s.rr_thumbnail_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-14 h-14 rounded object-cover flex-shrink-0" />}
                </div>
                {s.rr_banner_url && <img src={s.rr_banner_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-full rounded mt-2 max-h-40 object-cover" />}
                {footer && <div className="text-[#8e8ea0] text-xs pt-2 border-t border-[#3f4147]">{footer}</div>}
              </div>
            </div>
            {/* Buttons Preview */}
            {entries.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {entries.map((e, i) => {
                  const bs = BUTTON_STYLES.find(b => b.value === e.button_style) || BUTTON_STYLES[0];
                  return (
                    <button key={i} className="px-3 py-1.5 rounded text-white text-xs font-semibold" style={{ background: bs.discord }}>
                      {e.emoji ? `${e.emoji} ` : ""}{e.button_text || "Rolle"}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// INVITE TRACKER TAB
// ─────────────────────────────────────────────────────────────────────────────
function InviteTrackerTab({ guild, settings, set, save, saving }: any) {
  const s = settings;
  const [previewTab, setPreviewTab] = useState<"join" | "leaderboard" | "commands">("join");

  const colorHex    = s.invite_tracker_embed_color        || "#5865F2";
  const emojiJoin   = s.invite_tracker_emoji_join         || "👋";
  const emojiInv    = s.invite_tracker_emoji_inviter      || "👤";
  const emojiCode   = s.invite_tracker_emoji_code         || "🔗";
  const emojiTotal  = s.invite_tracker_emoji_total        || "🎟";
  const emojiLb     = s.invite_tracker_emoji_leaderboard  || "🏆";
  const emojiTop1   = s.invite_tracker_emoji_top1         || "🥇";
  const emojiTop2   = s.invite_tracker_emoji_top2         || "🥈";
  const emojiTop3   = s.invite_tracker_emoji_top3         || "🥉";
  const joinTitle   = s.invite_tracker_join_title         || "Neues Mitglied!";
  const joinMsg     = s.invite_tracker_join_message       || "{user} wurde von {inviter} eingeladen!";
  const footerText  = s.invite_tracker_footer_text        || guild.name;

  let colorInt = 0x5865F2;
  try { colorInt = parseInt(colorHex.replace("#",""), 16); } catch {}
  const borderColor = `#${colorInt.toString(16).padStart(6,"0")}`;

  const previewMsg = joinMsg
    .replace("{user}", "@BeispielUser")
    .replace("{inviter}", "@InviterUser")
    .replace("{code}", "abc123")
    .replace("{total}", "15")
    .replace("{server}", guild.name);

  function reset() {
    ["invite_tracker_enabled","invite_tracker_channel","invite_tracker_join_title",
     "invite_tracker_join_message","invite_tracker_embed_color","invite_tracker_thumbnail_url",
     "invite_tracker_banner_url","invite_tracker_footer_text","invite_tracker_emoji_join",
     "invite_tracker_emoji_inviter","invite_tracker_emoji_code","invite_tracker_emoji_total",
     "invite_tracker_emoji_leaderboard","invite_tracker_emoji_top1","invite_tracker_emoji_top2",
     "invite_tracker_emoji_top3"
    ].forEach(k => set(k, null));
  }

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f] space-y-5" style={{ width: "520px", minWidth: "520px" }}>
        <div className="flex items-center justify-between">
          <div>
            <h2 className="font-bold text-white text-sm tracking-wide">INVITE TRACKER</h2>
            <p className="text-xs text-[#8e8ea0] mt-0.5">Trackt wer wen eingeladen hat</p>
          </div>
          <Toggle label="Invite Tracker aktivieren" checked={!!s.invite_tracker_enabled} onChange={(v: boolean) => set("invite_tracker_enabled", v)} />
        </div>

        {/* Einstellungen */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Einstellungen</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Tracker-Kanal ID</label>
            <input value={s.invite_tracker_channel ?? ""} onChange={e => set("invite_tracker_channel", e.target.value ? parseInt(e.target.value) : null)} placeholder="Kanal-ID" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
          </div>
        </div>

        {/* Join-Nachrichten */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Join-Nachrichten</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Join Titel</label>
            <input value={s.invite_tracker_join_title ?? ""} onChange={e => set("invite_tracker_join_title", e.target.value || null)} placeholder="Neues Mitglied!" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Join-Nachricht <span className="text-[#555] font-normal">{"{user}"} {"{inviter}"} {"{code}"} {"{total}"} {"{server}"}</span></label>
            <textarea value={s.invite_tracker_join_message ?? ""} onChange={e => set("invite_tracker_join_message", e.target.value || null)} rows={3} placeholder="{user} wurde von {inviter} eingeladen!" className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none resize-none" />
          </div>
        </div>

        {/* Embed-Design */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Embed-Design</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Farbe</label>
            <div className="flex gap-2 items-center">
              <input type="color" value={colorHex} onChange={e => set("invite_tracker_embed_color", e.target.value)} className="w-9 h-9 rounded cursor-pointer border-none bg-transparent" />
              <input value={colorHex} onChange={e => set("invite_tracker_embed_color", e.target.value)} placeholder="#5865F2" className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
            </div>
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Logo / Thumbnail URL</label>
            <input value={s.invite_tracker_thumbnail_url ?? ""} onChange={e => set("invite_tracker_thumbnail_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Banner / Bild URL</label>
            <input value={s.invite_tracker_banner_url ?? ""} onChange={e => set("invite_tracker_banner_url", e.target.value || null)} placeholder="https://..." className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Footer Text</label>
            <input value={s.invite_tracker_footer_text ?? ""} onChange={e => set("invite_tracker_footer_text", e.target.value || null)} placeholder={guild.name} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
          </div>
        </div>

        {/* Custom Emojis */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-3 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Custom Emojis</p>
          <div className="grid grid-cols-2 gap-3">
            {([
              ["Join Emoji",       "invite_tracker_emoji_join",         "👋"],
              ["Einlader Emoji",   "invite_tracker_emoji_inviter",      "👤"],
              ["Code Emoji",       "invite_tracker_emoji_code",         "🔗"],
              ["Gesamt Emoji",     "invite_tracker_emoji_total",        "🎟"],
              ["Leaderboard Emoji","invite_tracker_emoji_leaderboard",  "🏆"],
              ["Top 1",            "invite_tracker_emoji_top1",         "🥇"],
              ["Top 2",            "invite_tracker_emoji_top2",         "🥈"],
              ["Top 3",            "invite_tracker_emoji_top3",         "🥉"],
            ] as [string,string,string][]).map(([label, key, def]) => (
              <div key={key}>
                <label className="text-xs text-[#8e8ea0] mb-1 block">{label} <span className="text-[#444]">{def}</span></label>
                <input value={(s as any)[key] ?? ""} onChange={e => set(key, e.target.value || null)} placeholder={def} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-2 py-2 text-white text-sm text-center focus:border-[#5865F2] outline-none" />
              </div>
            ))}
          </div>
        </div>

        <div className="flex gap-3">
          <button onClick={reset} className="flex-1 border border-[#2a2a2a] hover:border-[#555] text-[#8e8ea0] hover:text-white rounded-lg py-2.5 text-sm transition-colors">Zurücksetzen</button>
          <button onClick={save} disabled={saving} className="flex-1 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">{saving ? "Speichert..." : "Speichern"}</button>
        </div>
      </div>

      {/* ── RIGHT: Live Preview ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        <div className="flex-shrink-0 px-4 pt-4 pb-0 border-b border-[#1f1f1f]">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-2">Live Previews</p>
          <div className="flex gap-1">
            {(["join", "leaderboard", "commands"] as const).map(t => (
              <button key={t} onClick={() => setPreviewTab(t)} className={`px-3 py-1.5 rounded-t text-xs font-semibold capitalize transition-colors ${previewTab === t ? "bg-[#1a1a1a] text-white border border-b-0 border-[#2a2a2a]" : "text-[#8e8ea0] hover:text-white"}`}>
                {t === "join" ? "Join-Nachricht" : t === "leaderboard" ? "/inviteleaderboard" : "Slash Commands"}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {/* JOIN-NACHRICHT */}
          {previewTab === "join" && (
            <div className="bg-[#313338] rounded-lg p-4 max-w-md">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                <div><span className="text-white text-sm font-semibold">Bot</span><span className="text-xs text-[#8e8ea0] ml-2">Heute</span></div>
              </div>
              <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
                <div className="p-3 space-y-2">
                  <div className="flex justify-between items-start gap-2">
                    <div>
                      <div className="font-semibold text-white text-sm">{emojiJoin} {joinTitle}</div>
                      <div className="text-[#dbdee1] text-xs mt-1">{previewMsg}</div>
                    </div>
                    {s.invite_tracker_thumbnail_url && (
                      <img src={s.invite_tracker_thumbnail_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-12 h-12 rounded object-cover flex-shrink-0" />
                    )}
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-xs mt-2">
                    <div><div className="text-white font-semibold">{emojiInv} Eingeladen von</div><div className="text-[#5865F2]">@InviterUser</div></div>
                    <div><div className="text-white font-semibold">{emojiCode} Code</div><div className="text-[#dbdee1] font-mono">abc123</div></div>
                    <div><div className="text-white font-semibold">{emojiTotal} Gesamt</div><div className="text-[#dbdee1]">15 Einladungen</div></div>
                  </div>
                  {s.invite_tracker_banner_url && (
                    <img src={s.invite_tracker_banner_url} alt="" onError={e=>(e.currentTarget.style.display="none")} className="w-full rounded mt-2 max-h-40 object-cover" />
                  )}
                  <div className="text-[#8e8ea0] text-xs pt-2 border-t border-[#3f4147]">{footerText}</div>
                </div>
              </div>
            </div>
          )}

          {/* LEADERBOARD */}
          {previewTab === "leaderboard" && (
            <div className="bg-[#313338] rounded-lg p-4 max-w-md">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                <span className="text-white text-sm font-semibold">Bot</span>
              </div>
              <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
                <div className="p-3 space-y-1">
                  <div className="font-semibold text-white text-sm mb-2">{emojiLb} Invite Leaderboard</div>
                  <div className="text-[#dbdee1] text-xs">{emojiTop1} <span className="text-[#5865F2]">@InviterUser</span> — <strong>15</strong> Einladungen</div>
                  <div className="text-[#dbdee1] text-xs">{emojiTop2} <span className="text-[#5865F2]">@User2</span> — <strong>9</strong> Einladungen</div>
                  <div className="text-[#dbdee1] text-xs">{emojiTop3} <span className="text-[#5865F2]">@User3</span> — <strong>5</strong> Einladungen</div>
                  <div className="text-[#dbdee1] text-xs"><strong>#4</strong> @User4 — <strong>3</strong> Einladungen</div>
                  <div className="text-[#8e8ea0] text-xs pt-2 border-t border-[#3f4147]">{guild.name}</div>
                </div>
              </div>
            </div>
          )}

          {/* SLASH COMMANDS */}
          {previewTab === "commands" && (
            <div className="space-y-3 max-w-md">
              <div className="bg-[#2b2d31] rounded-lg p-3 border border-[#3f4147]">
                <code className="text-xs text-[#dbdee1]"><span className="text-[#5865F2] font-semibold">/invites</span> <span className="text-[#8e8ea0]">[user]</span> — Zeigt die Einladungen eines Users</code>
              </div>
              <div className="bg-[#2b2d31] rounded-lg p-3 border border-[#3f4147]">
                <code className="text-xs text-[#dbdee1]"><span className="text-[#5865F2] font-semibold">/inviteleaderboard</span> — Top 10 Einlader des Servers</code>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// ROLE-ALL TAB
// ─────────────────────────────────────────────────────────────────────────────
function RoleallTab({ guild, settings, set, save, saving }: any) {
  const s = settings;
  const [previewTab, setPreviewTab] = useState<"start" | "verteilen" | "fertig" | "log" | "commands">("start");
  const [allowedInput, setAllowedInput] = useState("");

  const colorHex   = s.roleall_embed_color   || "#5865F2";
  const emojiTitle = s.roleall_emoji_title    || "👑";
  const emojiProg  = s.roleall_emoji_progress || "🟢";
  const emojiDone  = s.roleall_emoji_done     || "✅";
  const allowedRoles: string[] = s.roleall_allowed_roles || [];

  let colorInt = 0x5865F2;
  try { colorInt = parseInt(colorHex.replace("#", ""), 16); } catch {}
  const borderColor = `#${colorInt.toString(16).padStart(6, "0")}`;

  const fakeTotal   = 127;
  const fakeDone    = 51;
  const fakeSuccess = 125;
  const fakeFailed  = 2;
  const pct         = Math.round(fakeDone / fakeTotal * 100);
  const barFilled   = Math.round(10 * fakeDone / fakeTotal);
  const bar         = "█".repeat(barFilled) + "░".repeat(10 - barFilled);

  function addAllowed() {
    const v = allowedInput.trim();
    if (!v || allowedRoles.includes(v)) return;
    set("roleall_allowed_roles", [...allowedRoles, v]);
    setAllowedInput("");
  }
  function removeAllowed(id: string) {
    set("roleall_allowed_roles", allowedRoles.filter(r => r !== id));
  }

  return (
    <div className="flex h-full min-h-0">
      {/* ── LEFT ── */}
      <div className="overflow-y-auto p-6 border-r border-[#1f1f1f] space-y-5" style={{ width: "520px", minWidth: "520px" }}>
        <div>
          <h2 className="font-bold text-white text-sm tracking-wide">ROLE-ALL</h2>
          <p className="text-xs text-[#8e8ea0] mt-0.5">Gibt allen Servermitgliedern eine Rolle via <code className="bg-[#1f1f1f] px-1 rounded">/roleall</code></p>
        </div>

        {/* Log-Kanal */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Einstellungen</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Log-Kanal ID <span className="text-[#555]">(optional)</span></label>
            <input
              value={s.roleall_log_channel ?? ""}
              onChange={e => set("roleall_log_channel", e.target.value ? parseInt(e.target.value) : null)}
              placeholder="123456789"
              className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono"
            />
          </div>

          {/* Berechtigte Rollen */}
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Berechtigte Rollen IDs <span className="text-[#555]">(leer = nur ManageRoles)</span></label>
            <div className="flex gap-2 mb-2">
              <input
                value={allowedInput}
                onChange={e => setAllowedInput(e.target.value)}
                onKeyDown={e => e.key === "Enter" && addAllowed()}
                placeholder="Rollen-ID eingeben..."
                className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono"
              />
              <button onClick={addAllowed} className="bg-[#5865F2] hover:bg-[#4752c4] text-white px-3 py-2 rounded-lg text-sm font-semibold">+</button>
            </div>
            {allowedRoles.length > 0 && (
              <div className="space-y-1">
                {allowedRoles.map(id => (
                  <div key={id} className="flex items-center justify-between bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-1.5">
                    <span className="text-white text-xs font-mono">{id}</span>
                    <button onClick={() => removeAllowed(id)} className="text-[#ed4245] hover:text-red-400 text-xs ml-2">✕</button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Embed-Design */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-4 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Embed-Design</p>
          <div>
            <label className="text-xs text-[#8e8ea0] mb-1 block">Embed Farbe (Hex)</label>
            <div className="flex gap-2 items-center">
              <input type="color" value={colorHex} onChange={e => set("roleall_embed_color", e.target.value)} className="w-9 h-9 rounded cursor-pointer border-none bg-transparent" />
              <input value={colorHex} onChange={e => set("roleall_embed_color", e.target.value)} placeholder="#5865F2" className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
            </div>
          </div>
        </div>

        {/* Custom Emojis */}
        <div className="bg-[#1a1a1a] rounded-xl p-4 space-y-3 border border-[#232323]">
          <p className="text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider">Custom Emojis</p>
          <div className="grid grid-cols-3 gap-3">
            {([["Titel", "roleall_emoji_title", "👑"], ["Fortschritt", "roleall_emoji_progress", "🟢"], ["Fertig", "roleall_emoji_done", "✅"]] as [string, string, string][]).map(([label, key, def]) => (
              <div key={key}>
                <label className="text-xs text-[#8e8ea0] mb-1 block">{label} <span className="text-[#444]">(Standard: {def})</span></label>
                <input value={(s as any)[key] ?? ""} onChange={e => set(key, e.target.value || null)} placeholder={def} className="w-full bg-[#111] border border-[#2a2a2a] rounded-lg px-2 py-2 text-white text-sm text-center focus:border-[#5865F2] outline-none" />
              </div>
            ))}
          </div>
        </div>

        {/* Buttons */}
        <div className="flex gap-3">
          <button onClick={() => { set("roleall_log_channel", null); set("roleall_allowed_roles", []); set("roleall_embed_color", null); set("roleall_emoji_title", null); set("roleall_emoji_progress", null); set("roleall_emoji_done", null); }} className="flex-1 border border-[#2a2a2a] hover:border-[#555] text-[#8e8ea0] hover:text-white rounded-lg py-2.5 text-sm transition-colors">
            Zurücksetzen
          </button>
          <button onClick={save} disabled={saving} className="flex-1 bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm">
            {saving ? "Speichert..." : "Speichern"}
          </button>
        </div>
      </div>

      {/* ── RIGHT: Live Preview ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        <div className="flex-shrink-0 px-4 pt-4 pb-0 border-b border-[#1f1f1f]">
          <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest mb-2">Live Previews</p>
          <div className="flex gap-1">
            {(["start", "verteilen", "fertig", "log", "commands"] as const).map(t => (
              <button key={t} onClick={() => setPreviewTab(t)} className={`px-3 py-1.5 rounded-t text-xs font-semibold capitalize transition-colors ${previewTab === t ? "bg-[#1a1a1a] text-white border border-b-0 border-[#2a2a2a]" : "text-[#8e8ea0] hover:text-white"}`}>
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {/* START */}
          {previewTab === "start" && (
            <div>
              <p className="text-xs text-[#8e8ea0] uppercase font-bold mb-3">Das Rollen verteilen startet</p>
              <div className="bg-[#313338] rounded-lg p-4 max-w-md">
                <div className="flex items-center gap-2 mb-3">
                  <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                  <span className="text-white text-sm font-semibold">Bot</span>
                </div>
                <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
                  <div className="p-3 space-y-2">
                    <div className="font-semibold text-white text-sm">{emojiTitle} Das Rollen verteilen startet</div>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div><div className="text-white font-semibold">Rolle</div><div className="text-[#5865F2]">@Mitglied</div></div>
                      <div><div className="text-white font-semibold">Mitglieder</div><div className="text-[#dbdee1]"><strong>{fakeTotal}</strong></div></div>
                    </div>
                    <div className="text-xs text-[#dbdee1]">Dauer: Der Bot sollte dafür <strong>~1 Min.</strong> brauchen.</div>
                    <div className="text-[#8e8ea0] text-xs pt-1 border-t border-[#3f4147]">BeispielUser • {guild.name}</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* VERTEILEN */}
          {previewTab === "verteilen" && (
            <div>
              <p className="text-xs text-[#8e8ea0] uppercase font-bold mb-3">Es werden an **... Member** die Rolle verteilt.</p>
              <div className="bg-[#313338] rounded-lg p-4 max-w-md">
                <div className="flex items-center gap-2 mb-3">
                  <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                  <span className="text-white text-sm font-semibold">Bot</span>
                </div>
                <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
                  <div className="p-3 space-y-2">
                    <div className="font-semibold text-white text-sm">Es werden an <strong>{fakeTotal} Member</strong> die Rolle verteilt.</div>
                    <div className="text-xs text-[#dbdee1]"><span className="text-[#5865F2]">@Mitglied</span></div>
                    <div className="text-xs text-[#dbdee1] font-mono">{emojiProg} <code className="bg-[#1a1a1a] px-1 rounded">[{bar}]</code> {pct}%</div>
                    <div className="text-xs text-[#dbdee1]">Fortschritt: <strong>{fakeDone}/{fakeTotal}</strong></div>
                    <div className="text-xs text-[#dbdee1]">Der Bot sollte dafür <strong>~1 Min.</strong> brauchen.</div>
                    <div className="text-[#8e8ea0] text-xs pt-1 border-t border-[#3f4147]">(Bearbeitet)</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* FERTIG */}
          {previewTab === "fertig" && (
            <div>
              <p className="text-xs text-[#8e8ea0] uppercase font-bold mb-3">Roleall abgeschlossen</p>
              <div className="bg-[#313338] rounded-lg p-4 max-w-md">
                <div className="flex items-center gap-2 mb-3">
                  <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                  <span className="text-white text-sm font-semibold">Bot</span>
                </div>
                <div className="rounded overflow-hidden" style={{ borderLeft: "4px solid #57f287", background: "#2b2d31" }}>
                  <div className="p-3 space-y-2">
                    <div className="font-semibold text-white text-sm">{emojiDone} Roleall abgeschlossen</div>
                    <div className="text-xs text-[#dbdee1]">Rolle: <span className="text-[#5865F2]">@Mitglied</span> — Erfolgreich: <strong>{fakeSuccess}/{fakeTotal}</strong></div>
                    {fakeFailed > 0 && <div className="text-xs text-[#dbdee1]">❌ Fehlgeschlagen: <strong>{fakeFailed}</strong></div>}
                    <div className="text-[#8e8ea0] text-xs pt-1 border-t border-[#3f4147]">(Bearbeitet)</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* LOG */}
          {previewTab === "log" && (
            <div>
              <p className="text-xs text-[#8e8ea0] uppercase font-bold mb-3">Roleall Log</p>
              <div className="bg-[#313338] rounded-lg p-4 max-w-md">
                <div className="flex items-center gap-2 mb-3">
                  <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
                  <span className="text-white text-sm font-semibold">Bot</span>
                </div>
                <div className="rounded overflow-hidden" style={{ borderLeft: `4px solid ${borderColor}`, background: "#2b2d31" }}>
                  <div className="p-3 space-y-2">
                    <div className="font-semibold text-white text-sm">{emojiTitle} Roleall Log</div>
                    <div className="text-xs"><span className="text-white font-semibold">👤 Moderator</span><br/><span className="text-[#5865F2]">@BeispielUser</span></div>
                    <div className="grid grid-cols-3 gap-2 text-xs">
                      <div><div className="text-white font-semibold">🎭 Rolle</div><div className="text-[#5865F2]">@Mitglied</div></div>
                      <div><div className="text-white font-semibold">✅ Erfolgreich</div><div className="text-[#57f287]">{fakeSuccess}</div></div>
                      <div><div className="text-white font-semibold">❌ Fehlgeschlagen</div><div className="text-[#ed4245]">{fakeFailed}</div></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* COMMANDS */}
          {previewTab === "commands" && (
            <div>
              <p className="text-xs text-[#8e8ea0] uppercase font-bold mb-3">Slash Commands</p>
              <div className="bg-[#2b2d31] rounded-lg p-3 max-w-md border border-[#3f4147]">
                <code className="text-xs text-[#dbdee1]">
                  <span className="text-[#5865F2] font-semibold">/roleall</span> rolle:@Mitglied — Es werden an <strong>{fakeTotal} Member</strong> die Rolle verteilt.
                </code>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────────────────────────
// EMBED CREATOR TAB
// ─────────────────────────────────────────────────────────────────────────────
type EmbedData = {
  id?: number;
  name: string;
  channel_id: string;
  title: string;
  description: string;
  color: string;
  banner_url: string;
  logo_url: string;
  buttons: { label: string; url: string }[];
  footer: string;
};

const EMPTY_EMBED = (): EmbedData => ({
  name: "Neues Embed",
  channel_id: "",
  title: "",
  description: "",
  color: "#5865F2",
  banner_url: "",
  logo_url: "",
  buttons: [],
  footer: "",
});

function EmbedCreatorTab({ guildId }: { guildId: string }) {
  const [embeds, setEmbeds]         = useState<EmbedData[]>([]);
  const [selected, setSelected]     = useState<number | null>(null);
  const [draft, setDraft]           = useState<EmbedData>(EMPTY_EMBED());
  const [saving, setSaving]         = useState(false);
  const [sending, setSending]       = useState(false);
  const [deleting, setDeleting]     = useState(false);
  const [toast, setToastE]          = useState<{ msg: string; ok: boolean } | null>(null);
  const [loading, setLoading]       = useState(true);
  const sendingRef                  = useRef(false);

  const showToast = (msg: string, ok = true) => {
    setToastE({ msg, ok });
    setTimeout(() => setToastE(null), 3000);
  };

  const apiFetch = async (path: string, opts?: RequestInit) => {
    const r = await fetch(`/api/backend/${path}`, {
      ...opts,
      headers: { "Content-Type": "application/json", ...(opts?.headers ?? {}) },
    });
    const data = await r.json().catch(() => null);
    if (!r.ok) throw new Error(data?.detail ?? data?.error ?? `HTTP ${r.status}`);
    return data;
  };

  // Laden
  useEffect(() => {
    setLoading(true);
    apiFetch(`guild/${guildId}/embeds`)
      .then((data) => { setEmbeds(data ?? []); setLoading(false); })
      .catch(() => setLoading(false));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [guildId]);

  const selectEmbed = (idx: number) => {
    setSelected(idx);
    setDraft({ ...embeds[idx] });
  };

  const setD = (k: keyof EmbedData, v: any) =>
    setDraft((p) => ({ ...p, [k]: v }));

  const isComplete = draft.channel_id && draft.title && draft.description;

  // Speichern (create / update)
  const saveEmbed = async () => {
    setSaving(true);
    try {
      if (selected !== null && draft.id) {
        const updated = await apiFetch(`guild/${guildId}/embeds/${draft.id}`, {
          method: "PATCH",
          body: JSON.stringify(draft),
        });
        const next = [...embeds];
        next[selected] = updated;
        setEmbeds(next);
        setDraft(updated);
        showToast("Embed gespeichert!");
      } else {
        const created = await apiFetch(`guild/${guildId}/embeds`, {
          method: "POST",
          body: JSON.stringify(draft),
        });
        const next = [...embeds, created];
        setEmbeds(next);
        setSelected(next.length - 1);
        setDraft(created);
        showToast("Embed erstellt!");
      }
    } catch (e: any) {
      showToast(`Fehler: ${e.message}`, false);
    }
    setSaving(false);
  };

  // Speichern & Senden
  const saveAndSend = async () => {
    if (!isComplete || sendingRef.current) return;
    sendingRef.current = true;
    setSending(true);
    try {
      let embedId = draft.id;
      // Erst speichern falls noch nicht gespeichert
      if (!embedId) {
        const created = await apiFetch(`guild/${guildId}/embeds`, {
          method: "POST",
          body: JSON.stringify(draft),
        });
        const next = [...embeds, created];
        setEmbeds(next);
        setSelected(next.length - 1);
        setDraft(created);
        embedId = created.id;
      } else {
        await apiFetch(`guild/${guildId}/embeds/${embedId}`, {
          method: "PATCH",
          body: JSON.stringify(draft),
        });
      }
      await apiFetch(`guild/${guildId}/embeds/${embedId}/send`, { method: "POST" });
      showToast("Embed wurde gesendet!");
    } catch (e: any) {
      showToast(`Fehler: ${e.message}`, false);
    } finally {
      sendingRef.current = false;
      setSending(false);
    }
  };

  // Löschen
  const deleteEmbed = async () => {
    if (selected === null || !draft.id) return;
    setDeleting(true);
    try {
      await apiFetch(`guild/${guildId}/embeds/${draft.id}`, { method: "DELETE" });
      const next = embeds.filter((_, i) => i !== selected);
      setEmbeds(next);
      setSelected(null);
      setDraft(EMPTY_EMBED());
      showToast("Embed gelöscht!");
    } catch (e: any) {
      showToast(`Fehler: ${e.message}`, false);
    }
    setDeleting(false);
  };

  const colorInt = (() => {
    try { return parseInt(draft.color.replace("#", ""), 16); } catch { return 0x5865F2; }
  })();

  return (
    <div className="flex h-full min-h-0">
      {/* Toast */}
      {toast && (
        <div className={`fixed top-4 right-4 z-50 px-4 py-3 rounded-lg text-sm font-medium shadow-lg ${toast.ok ? "bg-[#23a55a] text-white" : "bg-[#ed4245] text-white"}`}>
          {toast.msg}
        </div>
      )}

      {/* ── LEFT: Liste + Formular ── */}
      <div className="overflow-y-auto border-r border-[#1f1f1f]" style={{ width: "520px", minWidth: "520px" }}>
        {/* Header */}
        <div className="sticky top-0 bg-[#161616] z-10 px-6 py-4 border-b border-[#1f1f1f] flex items-center justify-between">
          <div>
            <h2 className="font-bold text-white text-sm">EMBED CREATOR</h2>
            <p className="text-xs text-[#8e8ea0]">{embeds.length} Embed{embeds.length !== 1 ? "s" : ""} erstellt</p>
          </div>
          <button
            onClick={() => { setSelected(null); setDraft(EMPTY_EMBED()); }}
            className="bg-[#5865F2] hover:bg-[#4752c4] text-white text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors"
          >
            + Neues Embed
          </button>
        </div>

        {/* Embed-Liste (Chips) */}
        {embeds.length > 0 && (
          <div className="px-6 pt-4 flex flex-wrap gap-2">
            {embeds.map((e, i) => (
              <button
                key={e.id ?? i}
                onClick={() => selectEmbed(i)}
                className={`text-xs px-3 py-1.5 rounded-full border transition-colors ${selected === i ? "bg-[#5865F2] border-[#5865F2] text-white" : "border-[#2a2a2a] text-[#8e8ea0] hover:border-[#5865F2] hover:text-white"}`}
              >
                {e.name || "Embed"}
              </button>
            ))}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-20 text-[#8e8ea0]">Lädt...</div>
        ) : (
          <div className="px-6 py-6 space-y-4">
            {/* Status-Badge */}
            <div className={`inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full font-medium ${isComplete ? "bg-[#23a55a]/20 text-[#23a55a]" : "bg-[#f0a232]/20 text-[#f0a232]"}`}>
              <span className={`w-1.5 h-1.5 rounded-full ${isComplete ? "bg-[#23a55a]" : "bg-[#f0a232]"}`} />
              {isComplete ? "Vollständig" : "Unvollständig"}
            </div>

            {/* Name */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Name (intern)</label>
              <input value={draft.name} onChange={(e) => setD("name", e.target.value)} placeholder="z.B. Kaufen-Embed" className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
            </div>

            {/* Channel ID */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Channel-ID <span className="text-red-400">*</span></label>
              <input value={draft.channel_id} onChange={(e) => setD("channel_id", e.target.value)} placeholder="z.B. 1487461292544495698" className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
            </div>

            {/* Titel */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Titel <span className="text-red-400">*</span></label>
              <input value={draft.title} onChange={(e) => setD("title", e.target.value)} placeholder="Embed-Titel" maxLength={256} className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
            </div>

            {/* Beschreibung */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Beschreibung <span className="text-red-400">*</span></label>
              <textarea value={draft.description} onChange={(e) => setD("description", e.target.value)} placeholder="Beschreibe den Inhalt..." rows={4} maxLength={4096} className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none resize-none" />
            </div>

            {/* Farbe */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Hex Farbe</label>
              <div className="flex gap-2 items-center">
                <input type="color" value={draft.color} onChange={(e) => setD("color", e.target.value)} className="w-9 h-9 rounded cursor-pointer border-none bg-transparent" />
                <input value={draft.color} onChange={(e) => setD("color", e.target.value)} placeholder="#5865F2" maxLength={10} className="flex-1 bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none font-mono" />
              </div>
            </div>

            {/* Banner URL */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Banner URL <span className="text-[#555]">(optional)</span></label>
              <input value={draft.banner_url} onChange={(e) => setD("banner_url", e.target.value)} placeholder="https://..." className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
            </div>

            {/* Logo URL */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Logo / Thumbnail URL <span className="text-[#555]">(optional)</span></label>
              <input value={draft.logo_url} onChange={(e) => setD("logo_url", e.target.value)} placeholder="https://..." className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
            </div>

            {/* Buttons */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs text-[#8e8ea0]">Buttons (max. 5) <span className="text-[#555]">(optional)</span></label>
                {draft.buttons.length < 5 && (
                  <button onClick={() => setD("buttons", [...draft.buttons, { label: "", url: "" }])} className="text-xs text-[#5865F2] hover:text-white transition-colors">
                    + Button hinzufügen ({draft.buttons.length}/5)
                  </button>
                )}
              </div>
              {draft.buttons.map((btn, bi) => (
                <div key={bi} className="flex gap-2 items-center mb-2">
                  <input value={btn.label} onChange={(e) => { const b = [...draft.buttons]; b[bi] = { ...b[bi], label: e.target.value }; setD("buttons", b); }} placeholder="Label" className="flex-1 bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none" />
                  <input value={btn.url} onChange={(e) => { const b = [...draft.buttons]; b[bi] = { ...b[bi], url: e.target.value }; setD("buttons", b); }} placeholder="https://..." className="flex-[2] bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-2 py-1.5 text-white text-xs focus:border-[#5865F2] outline-none" />
                  <button onClick={() => setD("buttons", draft.buttons.filter((_, j) => j !== bi))} className="text-[#ed4245] hover:text-red-300 text-xs px-1">✕</button>
                </div>
              ))}
            </div>

            {/* Footer */}
            <div>
              <label className="text-xs text-[#8e8ea0] mb-1 block">Footer <span className="text-[#555]">(optional)</span></label>
              <input value={draft.footer} onChange={(e) => setD("footer", e.target.value)} placeholder="Footer-Text" maxLength={2048} className="w-full bg-[#1f1f1f] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm focus:border-[#5865F2] outline-none" />
            </div>

            {/* Action Buttons */}
            <div className="flex gap-2 pt-2">
              <button onClick={saveEmbed} disabled={saving} className="flex-1 bg-[#2a2a2a] hover:bg-[#333] disabled:opacity-50 text-white text-sm font-medium py-2.5 rounded-lg transition-colors">
                {saving ? "Speichert..." : "Speichern"}
              </button>
              <button onClick={saveAndSend} disabled={!isComplete || sending} className="flex-[2] bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-semibold py-2.5 rounded-lg transition-colors">
                {sending ? "Sendet..." : "Speichern & Senden"}
              </button>
            </div>
            {selected !== null && draft.id && (
              <button onClick={deleteEmbed} disabled={deleting} className="w-full text-xs text-[#ed4245] hover:text-red-300 py-2 transition-colors">
                {deleting ? "Löscht..." : "Embed löschen"}
              </button>
            )}
          </div>
        )}
      </div>

      {/* ── RIGHT: LIVE PREVIEW ── */}
      <div className="flex-1 flex flex-col overflow-hidden bg-[#111111]">
        {/* Sticky Header */}
        <div className="flex-shrink-0 px-4 pt-4 pb-3 border-b border-[#1f1f1f] bg-[#111111]">
          <div className="text-xs font-bold text-[#8e8ea0] uppercase tracking-widest">Live Vorschau</div>
          <p className="text-xs text-[#555] mt-0.5">So sieht dein Embed in Discord aus</p>
        </div>

        {/* Discord Embed Preview */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="bg-[#313338] rounded-lg p-4 max-w-md">
            {/* Bot Avatar Row */}
            <div className="flex items-center gap-2 mb-3">
              <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-xs font-bold">B</div>
              <div>
                <span className="text-white text-sm font-semibold">Bot</span>
                <span className="text-xs text-[#8e8ea0] ml-2">Heute</span>
              </div>
            </div>

            {/* Embed Card */}
            <div
              className="rounded overflow-hidden"
              style={{ borderLeft: `4px solid #${colorInt.toString(16).padStart(6, "0")}`, background: "#2b2d31" }}
            >
              <div className="p-3">
                <div className="flex justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    {draft.title && <div className="font-semibold text-white text-sm mb-1 break-words">{draft.title}</div>}
                    {draft.description && <div className="text-[#dbdee1] text-xs leading-relaxed whitespace-pre-wrap break-words">{draft.description}</div>}
                  </div>
                  {draft.logo_url && (
                    <img src={draft.logo_url} alt="" onError={(e) => (e.currentTarget.style.display = "none")} className="w-14 h-14 rounded object-cover flex-shrink-0" />
                  )}
                </div>

                {draft.banner_url && (
                  <img src={draft.banner_url} alt="" onError={(e) => (e.currentTarget.style.display = "none")} className="w-full rounded mt-2 max-h-48 object-cover" />
                )}

                {draft.footer && (
                  <div className="text-[#8e8ea0] text-xs mt-2 pt-2 border-t border-[#3f4147]">{draft.footer}</div>
                )}
              </div>
            </div>

            {/* Link Buttons */}
            {draft.buttons.filter(b => b.label || b.url).length > 0 && (
              <div className="flex flex-wrap gap-1 mt-2">
                {draft.buttons.filter(b => b.label).map((btn, i) => (
                  <div key={i} className="bg-[#4e5058] hover:bg-[#6d6f78] text-white text-xs px-3 py-1.5 rounded flex items-center gap-1 cursor-pointer transition-colors">
                    {btn.label}
                    <span className="text-[#8e8ea0] text-xs">↗</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Empty State */}
          {!draft.title && !draft.description && (
            <p className="text-[#555] text-xs mt-4 text-center">Fülle Titel und Beschreibung aus um die Vorschau zu sehen.</p>
          )}
        </div>
      </div>
    </div>
  );
}
