"use client";
import { useEffect, useState } from "react";

// ── Types ──────────────────────────────────────────────────────────────────
interface BotEntry {
  id: number;
  bot_name: string;
  bot_avatar: string | null;
  guild_id: string;
  guild_name: string | null;
  status: "online" | "offline" | "starting" | "error";
  pid: number | null;
  error_msg: string | null;
  created_at: string;
}

// ── Wizard Steps ────────────────────────────────────────────────────────────
type WizardStep = "form" | "validating" | "preview" | "deploying" | "done";

interface IntentsInfo {
  presence:        boolean;
  guild_members:   boolean;
  message_content: boolean;
}

interface ValidatedInfo {
  bot:     { id: string; name: string; avatar: string | null };
  guild:   { id: string; name: string; icon: string | null };
  token:   string;
  intents: IntentsInfo;
}

// ── Status Badge ────────────────────────────────────────────────────────────
function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { color: string; label: string }> = {
    online:   { color: "bg-[#3ba55c]", label: "Online" },
    offline:  { color: "bg-[#4f545c]", label: "Offline" },
    starting: { color: "bg-[#faa81a]", label: "Startet…" },
    error:    { color: "bg-[#ed4245]", label: "Fehler" },
  };
  const s = map[status] ?? map.offline;
  return (
    <span className="flex items-center gap-1.5 text-xs font-semibold">
      <span className={`w-2 h-2 rounded-full ${s.color} ${status === "starting" ? "animate-pulse" : ""}`} />
      {s.label}
    </span>
  );
}

// ── Smart Error Display ──────────────────────────────────────────────────────
function ErrorDisplay({ msg }: { msg: string }) {
  const urlMatch = msg.match(/https:\/\/discord\.com\/oauth2\/authorize[^\s\n]*/);
  const inviteUrl = urlMatch?.[0];
  const lines = msg.split('\n').filter(l => l.trim());
  return (
    <div className="bg-[#ed4245]/10 border border-[#ed4245]/30 rounded-xl px-4 py-3 mb-4">
      {lines.map((line, i) => {
        if (inviteUrl && line.includes(inviteUrl)) {
          return (
            <p key={i} className="mt-1.5">
              <a
                href={inviteUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block bg-[#5865F2] hover:bg-[#4752c4] text-white text-xs font-semibold px-3 py-1.5 rounded-lg transition-colors"
              >
                Bot jetzt einladen →
              </a>
            </p>
          );
        }
        return <p key={i} className={`text-[#ed4245] text-sm ${i > 0 ? "mt-1" : ""}`}>{line}</p>;
      })}
    </div>
  );
}

// ── Onboarding Wizard ────────────────────────────────────────────────────────
function AddBotWizard({ onDone }: { onDone: () => void }) {
  const [step, setStep]       = useState<WizardStep>("form");
  const [token, setToken]     = useState("");
  const [guildId, setGuildId] = useState("");
  const [error, setError]     = useState("");
  const [info, setInfo]       = useState<ValidatedInfo | null>(null);

  // Inputs bereinigen
  function cleanToken(v: string)   { return v.replace(/[\s\r\n]/g, ''); }
  function cleanGuildId(v: string) { return v.replace(/\D/g, ''); }

  async function handleValidate() {
    const t = cleanToken(token);
    const g = cleanGuildId(guildId);
    if (!t) {
      setError("Bitte den Bot-Token eingeben.");
      return;
    }
    if (!g || g.length < 15) {
      setError("Ungültige Server-ID – nur Zahlen, 17–19 Stellen.\nRechtsklick auf Server → Server-ID kopieren (Entwicklermodus aktiv).");
      return;
    }
    setError("");
    setStep("validating");
    try {
      const res = await fetch("/api/backend/bots/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: t, guild_id: g }),
      });
      const d = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(d?.detail || `HTTP ${res.status} – Validierung fehlgeschlagen`);
      setInfo({ bot: d.bot, guild: d.guild, token: t, intents: d.intents ?? { presence: false, guild_members: false, message_content: false } });
      setStep("preview");
    } catch (e: any) {
      setError(e.message ?? "Unbekannter Fehler");
      setStep("form");
    }
  }

  async function handleDeploy() {
    if (!info) return;
    setStep("deploying");
    try {
      const res = await fetch("/api/backend/bots", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token:          info.token,
          guild_id:       info.guild.id,
          bot_name:       info.bot.name,
          bot_avatar:     info.bot.avatar,
          bot_discord_id: info.bot.id,
          guild_name:     info.guild.name,
        }),
      });
      const d = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(d?.detail || `HTTP ${res.status} – Deploy fehlgeschlagen`);
      setStep("done");
    } catch (e: any) {
      setError(e.message ?? "Unbekannter Fehler");
      setStep("preview");
    }
  }

  // ── Form Step ──
  if (step === "form") return (
    <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-8 max-w-lg mx-auto">
      <h2 className="text-xl font-bold text-white mb-2">Bot hinzufügen</h2>

      {/* Schritt-Anleitung */}
      <div className="bg-[#0d0d0d] border border-[#2a2a2a] rounded-xl p-4 mb-6 text-xs text-[#8e8ea0] space-y-1.5">
        <p className="font-semibold text-[#b0b0b0] mb-2">So funktioniert es:</p>
        <p>1. Token aus dem <a href="https://discord.com/developers/applications" target="_blank" rel="noopener noreferrer" className="text-[#5865F2] underline">Discord Developer Portal</a> kopieren (Bot → Token)</p>
        <p>2. Bot in deinen Server einladen (OAuth2 → URL Generator)</p>
        <p>3. Server-ID eingeben (Rechtsklick auf Server → ID kopieren, Entwicklermodus aktiv)</p>
      </div>

      <label className="block text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider mb-1">Bot-Token</label>
      <input
        type="password"
        value={token}
        onChange={e => setToken(e.target.value)}
        onKeyDown={e => e.key === "Enter" && handleValidate()}
        placeholder="MTI4N..."
        className="w-full bg-[#0d0d0d] border border-[#2a2a2a] rounded-xl px-4 py-3 text-white text-sm mb-4 focus:border-[#5865F2] outline-none font-mono"
      />

      <label className="block text-xs font-semibold text-[#8e8ea0] uppercase tracking-wider mb-1">Server-ID (Guild-ID)</label>
      <input
        type="text"
        value={guildId}
        onChange={e => setGuildId(e.target.value)}
        onKeyDown={e => e.key === "Enter" && handleValidate()}
        placeholder="123456789012345678"
        inputMode="numeric"
        className="w-full bg-[#0d0d0d] border border-[#2a2a2a] rounded-xl px-4 py-3 text-white text-sm mb-2 focus:border-[#5865F2] outline-none font-mono"
      />
      <p className="text-xs text-[#555] mb-5">
        Nur Zahlen · 17–19 Stellen · Entwicklermodus in Discord aktivieren
      </p>

      {error && <ErrorDisplay msg={error} />}

      <button
        onClick={handleValidate}
        className="w-full bg-[#5865F2] hover:bg-[#4752c4] text-white font-semibold py-3 rounded-xl transition-colors"
      >
        Validieren →
      </button>
    </div>
  );

  // ── Validating Step ──
  if (step === "validating") return (
    <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-8 max-w-lg mx-auto text-center">
      <div className="w-10 h-10 border-4 border-[#5865F2] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
      <p className="text-white font-semibold">Prüfe Token & Server…</p>
      <p className="text-[#8e8ea0] text-sm mt-1">Verbindung zu Discord API…</p>
    </div>
  );

  // ── Preview Step ──
  if (step === "preview" && info) return (
    <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-8 max-w-lg mx-auto">
      <div className="flex items-center gap-2 mb-6">
        <div className="w-5 h-5 rounded-full bg-[#3ba55c] flex items-center justify-center">
          <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
        </div>
        <span className="text-[#3ba55c] font-semibold text-sm">Validierung erfolgreich</span>
      </div>

      <div className="flex items-center gap-4 bg-[#0d0d0d] rounded-xl p-4 mb-4">
        {info.bot.avatar
          ? <img src={info.bot.avatar} className="w-14 h-14 rounded-full" alt="bot" />
          : <div className="w-14 h-14 rounded-full bg-[#5865F2] flex items-center justify-center text-white font-bold text-xl">{info.bot.name[0]}</div>
        }
        <div>
          <p className="text-white font-bold text-lg">{info.bot.name}</p>
          <p className="text-[#8e8ea0] text-xs">Bot-ID: {info.bot.id}</p>
        </div>
      </div>

      <div className="flex items-center gap-3 bg-[#0d0d0d] rounded-xl p-4 mb-6">
        {info.guild.icon
          ? <img src={info.guild.icon} className="w-10 h-10 rounded-xl" alt="server" />
          : <div className="w-10 h-10 rounded-xl bg-[#2a2a2a] flex items-center justify-center text-white text-sm font-bold">{info.guild.name?.[0]}</div>
        }
        <div>
          <p className="text-white font-semibold">{info.guild.name}</p>
          <p className="text-[#8e8ea0] text-xs">ID: {info.guild.id}</p>
        </div>
      </div>

      {error && <ErrorDisplay msg={error} />}

      {/* Intents-Status */}
      <div className="bg-[#0d0d0d] rounded-xl p-4 mb-6">
        <p className="text-xs font-bold text-[#8e8ea0] uppercase tracking-wider mb-3">Intent-Prüfung</p>
        {[
          { key: "presence",        label: "Presence Intent",       desc: "Online-Status, Aktivitäten" },
          { key: "guild_members",   label: "Server Members Intent", desc: "Mitglieder-Joins/-Leaves" },
          { key: "message_content", label: "Message Content Intent",desc: "Nachrichteninhalte lesen" },
        ].map(({ key, label, desc }) => {
          const active = info.intents[key as keyof IntentsInfo];
          return (
            <div key={key} className="flex items-center justify-between py-1.5">
              <div>
                <p className="text-sm text-white">{label}</p>
                <p className="text-xs text-[#555]">{desc}</p>
              </div>
              <span className={`flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1 rounded-full ${
                active
                  ? "bg-[#3ba55c]/15 text-[#3ba55c]"
                  : "bg-[#ed4245]/10 text-[#ed4245]"
              }`}>
                <span className={`w-1.5 h-1.5 rounded-full ${active ? "bg-[#3ba55c]" : "bg-[#ed4245]"}`} />
                {active ? "Aktiv" : "Inaktiv"}
              </span>
            </div>
          );
        })}
        {(!info.intents.presence || !info.intents.guild_members || !info.intents.message_content) && (
          <div className="mt-3 bg-[#faa61a]/10 border border-[#faa61a]/30 rounded-lg px-3 py-2 text-xs text-[#faa61a]">
            ⚠ Deaktivierte Intents einschalten unter{" "}
            <a
              href={`https://discord.com/developers/applications/${info.bot.id}/bot`}
              target="_blank"
              rel="noopener noreferrer"
              className="underline hover:text-white"
            >
              discord.com/developers → Bot → Privileged Gateway Intents
            </a>
          </div>
        )}
      </div>

      <div className="flex gap-3">
        <button
          onClick={() => { setStep("form"); setError(""); }}
          className="flex-1 bg-[#1e1e1e] hover:bg-[#2a2a2a] text-white py-3 rounded-xl text-sm transition-colors"
        >
          Zurück
        </button>
        <button
          onClick={handleDeploy}
          className="flex-1 bg-[#3ba55c] hover:bg-[#2d8b4e] text-white font-semibold py-3 rounded-xl transition-colors"
        >
          Bot deployen 🚀
        </button>
      </div>
    </div>
  );

  // ── Deploying Step ──
  if (step === "deploying") return (
    <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-8 max-w-lg mx-auto text-center">
      <div className="w-10 h-10 border-4 border-[#3ba55c] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
      <p className="text-white font-semibold">Bot wird deployed…</p>
      <p className="text-[#8e8ea0] text-sm mt-1">Startet Bot-Prozess auf dem Server…</p>
    </div>
  );

  // ── Done Step ──
  return (
    <div className="bg-[#161616] border border-[#3ba55c] rounded-2xl p-8 max-w-lg mx-auto text-center">
      <div className="w-16 h-16 rounded-full bg-[#3ba55c]/20 flex items-center justify-center mx-auto mb-4">
        <svg className="w-8 h-8 text-[#3ba55c]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      </div>
      <h2 className="text-xl font-bold text-white mb-2">Bot ist online!</h2>
      <p className="text-[#8e8ea0] text-sm mb-6">
        Dein Bot läuft jetzt 24/7 auf dem Server. Du kannst ihn hier überwachen und verwalten.
      </p>
      <button
        onClick={onDone}
        className="bg-[#5865F2] hover:bg-[#4752c4] text-white font-semibold px-8 py-3 rounded-xl transition-colors"
      >
        Zur Übersicht
      </button>
    </div>
  );
}

// ── Bot Card ─────────────────────────────────────────────────────────────────
function BotCard({ bot, onRestart, onDelete }: {
  bot: BotEntry;
  onRestart: (id: number) => void;
  onDelete:  (id: number) => void;
}) {
  return (
    <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-5 flex flex-col gap-4">
      <div className="flex items-center gap-3">
        {bot.bot_avatar
          ? <img src={bot.bot_avatar} className="w-12 h-12 rounded-full" alt="bot" />
          : <div className="w-12 h-12 rounded-full bg-[#5865F2] flex items-center justify-center text-white font-bold text-lg">{bot.bot_name[0]}</div>
        }
        <div className="flex-1 min-w-0">
          <p className="text-white font-bold truncate">{bot.bot_name}</p>
          <p className="text-[#8e8ea0] text-xs truncate">Server: {bot.guild_name || bot.guild_id}</p>
        </div>
        <StatusBadge status={bot.status} />
      </div>

      {bot.error_msg && (
        <div className="bg-[#ed4245]/10 border border-[#ed4245]/30 rounded-lg px-3 py-2 text-xs text-[#ed4245]">
          {bot.error_msg}
        </div>
      )}

      <div className="flex gap-2">
        <button
          onClick={() => onRestart(bot.id)}
          className="flex-1 bg-[#1e1e1e] hover:bg-[#2a2a2a] text-white text-xs py-2 rounded-lg transition-colors"
        >
          ↺ Neustart
        </button>
        <button
          onClick={() => onDelete(bot.id)}
          className="flex-1 bg-[#ed4245]/10 hover:bg-[#ed4245]/20 text-[#ed4245] text-xs py-2 rounded-lg transition-colors"
        >
          Löschen
        </button>
      </div>
    </div>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function BotsPage() {
  const [bots, setBots]       = useState<BotEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [showWizard, setShowWizard] = useState(false);

  async function loadBots() {
    try {
      const res = await fetch("/api/backend/bots");
      if (res.ok) setBots(await res.json());
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadBots(); }, []);

  // Auto-Refresh alle 10s für Status-Updates
  useEffect(() => {
    const t = setInterval(loadBots, 10000);
    return () => clearInterval(t);
  }, []);

  async function handleRestart(id: number) {
    await fetch(`/api/backend/bots/${id}/restart`, { method: "POST" });
    loadBots();
  }

  async function handleDelete(id: number) {
    if (!confirm("Bot wirklich löschen und stoppen?")) return;
    await fetch(`/api/backend/bots/${id}`, { method: "DELETE" });
    setBots(p => p.filter(b => b.id !== id));
  }

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="w-8 h-8 border-4 border-[#5865F2] border-t-transparent rounded-full animate-spin" />
    </div>
  );

  // Erster Start → Wizard direkt zeigen
  if (!loading && bots.length === 0 && !showWizard) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-4">
        <div className="text-center mb-8">
          <div className="w-20 h-20 rounded-2xl bg-[#5865F2]/20 flex items-center justify-center mx-auto mb-4">
            <svg className="w-10 h-10 text-[#5865F2]" fill="currentColor" viewBox="0 0 24 24">
              <path d="M20.317 4.37a19.791 19.791 0 0 0-4.885-1.515.074.074 0 0 0-.079.037c-.21.375-.444.864-.608 1.25a18.27 18.27 0 0 0-5.487 0 12.64 12.64 0 0 0-.617-1.25.077.077 0 0 0-.079-.037A19.736 19.736 0 0 0 3.677 4.37a.07.07 0 0 0-.032.027C.533 9.046-.32 13.58.099 18.057c.002.022.015.043.034.055a19.9 19.9 0 0 0 5.993 3.03.078.078 0 0 0 .084-.028c.462-.63.874-1.295 1.226-1.994a.076.076 0 0 0-.041-.106 13.107 13.107 0 0 1-1.872-.892.077.077 0 0 1-.008-.128 10.2 10.2 0 0 0 .372-.292.074.074 0 0 1 .077-.01c3.928 1.793 8.18 1.793 12.062 0a.074.074 0 0 1 .078.01c.12.098.246.198.373.292a.077.077 0 0 1-.006.127 12.299 12.299 0 0 1-1.873.892.077.077 0 0 0-.041.107c.36.698.772 1.362 1.225 1.993a.076.076 0 0 0 .084.028 19.839 19.839 0 0 0 6.002-3.03.077.077 0 0 0 .032-.054c.5-5.177-.838-9.674-3.549-13.66a.061.061 0 0 0-.031-.03z"/>
            </svg>
          </div>
          <h1 className="text-2xl font-bold text-white mb-2">Willkommen beim Bot-Hosting</h1>
          <p className="text-[#8e8ea0] text-sm max-w-sm mx-auto">
            Füge deinen Discord-Bot hinzu und wir hosten ihn 24/7 auf unserem Server — vollautomatisch.
          </p>
        </div>
        <AddBotWizard onDone={() => { setShowWizard(false); loadBots(); }} />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white">Meine Bots</h1>
          <p className="text-[#8e8ea0] text-sm mt-1">{bots.length} Bot{bots.length !== 1 ? "s" : ""} aktiv</p>
        </div>
        <button
          onClick={() => setShowWizard(true)}
          className="bg-[#5865F2] hover:bg-[#4752c4] text-white font-semibold px-5 py-2.5 rounded-xl text-sm transition-colors"
        >
          + Bot hinzufügen
        </button>
      </div>

      {showWizard && (
        <div className="mb-8">
          <AddBotWizard onDone={() => { setShowWizard(false); loadBots(); }} />
        </div>
      )}

      {bots.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {bots.map(bot => (
            <BotCard key={bot.id} bot={bot} onRestart={handleRestart} onDelete={handleDelete} />
          ))}
        </div>
      ) : (
        !showWizard && (
          <p className="text-center text-[#555] py-12">Noch keine Bots vorhanden.</p>
        )
      )}
    </div>
  );
}
