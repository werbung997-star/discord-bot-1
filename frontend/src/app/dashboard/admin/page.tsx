"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";

const ADMIN_AUTH_KEY = "dashboard_admin_auth";

// ── Passwort-Gate ────────────────────────────────────────────────────────────
function AdminPasswordGate({ children }: { children: React.ReactNode }) {
  const [authed, setAuthed]   = useState<boolean | null>(null);
  const [pw, setPw]           = useState("");
  const [error, setError]     = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem(ADMIN_AUTH_KEY);
    if (saved === "1") setAuthed(true);
    else               setAuthed(false);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!pw.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/backend/admin/verify-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: pw.trim() }),
      });
      const d = await res.json();
      if (d.ok) {
        localStorage.setItem(ADMIN_AUTH_KEY, "1");
        setAuthed(true);
      } else {
        setError("Falsches Passwort — bitte erneut versuchen.");
        setPw("");
      }
    } catch {
      setError("Verbindungsfehler.");
    }
    setLoading(false);
  }

  if (authed === null) {
    return (
      <div className="min-h-screen bg-[#0D0D0D] flex items-center justify-center">
        <div className="w-6 h-6 border-2 border-[#5865F2] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!authed) {
    return (
      <div className="min-h-screen bg-[#0D0D0D] flex items-center justify-center px-4">
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-1/3 left-1/3 w-80 h-80 bg-[#5865F2]/5 rounded-full blur-3xl" />
        </div>
        <div className="relative w-full max-w-sm">
          <div className="text-center mb-6">
            <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-[#5865F2]/15 border border-[#5865F2]/30 mb-3">
              <span className="text-2xl">🛡️</span>
            </div>
            <h1 className="text-xl font-bold text-white">Admin-Bereich</h1>
            <p className="text-[#8e8ea0] text-sm mt-1">Passwort erforderlich</p>
          </div>
          <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-6">
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-xs text-[#8e8ea0] font-semibold uppercase tracking-wider block mb-2">
                  Admin-Passwort
                </label>
                <input
                  type="password"
                  value={pw}
                  onChange={e => { setPw(e.target.value); setError(""); }}
                  placeholder="Passwort eingeben…"
                  autoFocus
                  className="w-full bg-[#111] border border-[#2a2a2a] rounded-xl px-4 py-3 text-white text-sm placeholder-[#444] focus:border-[#5865F2] outline-none transition-colors"
                />
              </div>
              {error && (
                <div className="flex items-center gap-2 bg-[#ed4245]/10 border border-[#ed4245]/30 rounded-lg px-4 py-2.5 text-[#ed4245] text-sm">
                  ⚠ {error}
                </div>
              )}
              <button
                type="submit"
                disabled={loading || !pw.trim()}
                className="w-full bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-40 text-white font-semibold py-3 rounded-xl transition-colors text-sm"
              >
                {loading ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Prüfe…
                  </span>
                ) : "Bestätigen"}
              </button>
            </form>
          </div>
          <div className="text-center mt-4">
            <Link href="/dashboard" className="text-xs text-[#555] hover:text-[#8e8ea0] transition-colors">
              ← Zurück zum Dashboard
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <>
      {children}
      <button
        onClick={() => { localStorage.removeItem(ADMIN_AUTH_KEY); setAuthed(false); }}
        className="fixed bottom-4 left-4 z-50 text-xs text-[#555] hover:text-[#ed4245] transition-colors px-3 py-1.5 bg-[#161616] border border-[#2a2a2a] rounded-full"
      >
        🔒 Admin abmelden
      </button>
    </>
  );
}

// ── Types ────────────────────────────────────────────────────────────────────
const UNIT_OPTIONS = [
  { label: "Minuten", factor: 1 / 60 },
  { label: "Stunden", factor: 1 },
  { label: "Tage",    factor: 24 },
  { label: "Wochen",  factor: 168 },
  { label: "Monate",  factor: 720 },
];

function toDurationHours(amount: string, unit: string): number | null {
  const n = parseFloat(amount);
  if (!n || n <= 0) return null;
  const u = UNIT_OPTIONS.find(o => o.label === unit);
  return u ? Math.round(n * u.factor * 100) / 100 : null;
}

interface KeyEntry {
  id: number;
  name: string;
  key_masked: string;
  expires_at: string | null;
  created_at: string | null;
  last_used_at: string | null;
}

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

function fmtDate(iso: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
}

function expLabel(iso: string | null) {
  if (!iso) return { text: "Läuft nie ab", color: "text-[#3ba55c]" };
  const diff = new Date(iso).getTime() - Date.now();
  if (diff < 0) return { text: "Abgelaufen", color: "text-[#ed4245]" };
  const h = Math.floor(diff / 3_600_000);
  const d = Math.floor(h / 24);
  const text = d >= 1 ? `${d}d ${h % 24}h` : `${h}h ${Math.floor((diff % 3_600_000) / 60_000)}m`;
  const color = diff < 3_600_000 ? "text-[#faa61a]" : "text-[#8e8ea0]";
  return { text, color };
}

function genKey(len = 24) {
  const chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
  return Array.from(crypto.getRandomValues(new Uint8Array(len)))
    .map(b => chars[b % chars.length]).join("");
}

// ── Status Badge ─────────────────────────────────────────────────────────────
function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { dot: string; label: string; pulse?: boolean }> = {
    online:   { dot: "bg-[#3ba55c]", label: "Online" },
    offline:  { dot: "bg-[#4f545c]", label: "Offline" },
    starting: { dot: "bg-[#faa61a]", label: "Startet…", pulse: true },
    error:    { dot: "bg-[#ed4245]", label: "Fehler" },
  };
  const s = map[status] ?? map.offline;
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-white">
      <span className={`w-2 h-2 rounded-full ${s.dot} ${s.pulse ? "animate-pulse" : ""}`} />
      {s.label}
    </span>
  );
}

// ── Bot-Übersicht Sektion ────────────────────────────────────────────────────
function BotsSection() {
  const [bots, setBots]               = useState<BotEntry[]>([]);
  const [botsLoading, setBotsLoading] = useState(true);
  const [restartingId, setRestartingId] = useState<number | null>(null);

  const loadBots = useCallback(async () => {
    try {
      const r = await fetch("/api/backend/bots");
      if (r.ok) setBots(await r.json());
    } catch {}
    setBotsLoading(false);
  }, []);

  useEffect(() => {
    loadBots();
    const t = setInterval(loadBots, 8000);
    return () => clearInterval(t);
  }, [loadBots]);

  async function handleRestart(id: number) {
    setRestartingId(id);
    await fetch(`/api/backend/bots/${id}/restart`, { method: "POST" });
    await loadBots();
    setRestartingId(null);
  }

  async function handleDelete(id: number, name: string) {
    if (!confirm(`Bot "${name}" wirklich löschen und stoppen?`)) return;
    await fetch(`/api/backend/bots/${id}`, { method: "DELETE" });
    setBots(p => p.filter(b => b.id !== id));
  }

  // Statistiken
  const onlineCount  = bots.filter(b => b.status === "online").length;
  const offlineCount = bots.filter(b => b.status === "offline" || b.status === "error").length;

  return (
    <section>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-sm font-bold text-white uppercase tracking-wider">Bot-Übersicht</h2>
          {!botsLoading && bots.length > 0 && (
            <p className="text-xs text-[#555] mt-0.5">
              {bots.length} Bot{bots.length !== 1 ? "s" : ""} gesamt
              {" · "}
              <span className="text-[#3ba55c]">{onlineCount} online</span>
              {offlineCount > 0 && <span className="text-[#ed4245]"> · {offlineCount} offline</span>}
            </p>
          )}
        </div>
        <Link
          href="/dashboard/bots"
          className="text-xs text-[#5865F2] hover:text-[#7289da] transition-colors border border-[#5865F2]/30 hover:border-[#5865F2]/60 px-3 py-1.5 rounded-lg"
        >
          + Bot hinzufügen
        </Link>
      </div>

      {botsLoading ? (
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl py-10 text-center text-[#8e8ea0] text-sm">
          <div className="w-5 h-5 border-2 border-[#5865F2] border-t-transparent rounded-full animate-spin mx-auto mb-2" />
          Lädt Bots…
        </div>
      ) : bots.length === 0 ? (
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl py-10 text-center text-[#8e8ea0] text-sm">
          <p className="text-2xl mb-2">🤖</p>
          <p>Noch keine Bots konfiguriert.</p>
          <Link href="/dashboard/bots" className="text-xs text-[#5865F2] hover:underline mt-1 inline-block">
            Ersten Bot hinzufügen →
          </Link>
        </div>
      ) : (
        <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#2a2a2a] text-[#8e8ea0] text-xs uppercase tracking-wider">
                <th className="text-left px-5 py-3">Bot</th>
                <th className="text-left px-5 py-3 hidden sm:table-cell">Server</th>
                <th className="text-left px-5 py-3">Status</th>
                <th className="text-left px-5 py-3 hidden md:table-cell">PID</th>
                <th className="text-left px-5 py-3 hidden lg:table-cell">Hinzugefügt</th>
                <th className="px-5 py-3 text-right">Aktionen</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1f1f1f]">
              {bots.map(bot => (
                <tr key={bot.id} className="hover:bg-[#1a1a1a] transition-colors">
                  {/* Bot */}
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      {bot.bot_avatar ? (
                        <img src={bot.bot_avatar} className="w-8 h-8 rounded-full flex-shrink-0" alt="" />
                      ) : (
                        <div className="w-8 h-8 rounded-full bg-[#5865F2] flex items-center justify-center text-white text-sm font-bold flex-shrink-0">
                          {bot.bot_name[0]}
                        </div>
                      )}
                      <span className="font-medium text-white truncate max-w-[120px]">{bot.bot_name}</span>
                    </div>
                  </td>
                  {/* Server */}
                  <td className="px-5 py-3 hidden sm:table-cell text-[#8e8ea0] text-xs">
                    {bot.guild_name || bot.guild_id}
                  </td>
                  {/* Status */}
                  <td className="px-5 py-3">
                    <StatusBadge status={bot.status} />
                    {bot.error_msg && (
                      <p className="text-[10px] text-[#ed4245] mt-0.5 max-w-[140px] truncate" title={bot.error_msg}>
                        {bot.error_msg}
                      </p>
                    )}
                  </td>
                  {/* PID */}
                  <td className="px-5 py-3 hidden md:table-cell text-[#555] text-xs font-mono">
                    {bot.pid ?? "—"}
                  </td>
                  {/* Datum */}
                  <td className="px-5 py-3 hidden lg:table-cell text-[#8e8ea0] text-xs">
                    {fmtDate(bot.created_at)}
                  </td>
                  {/* Aktionen */}
                  <td className="px-5 py-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleRestart(bot.id)}
                        disabled={restartingId === bot.id}
                        title="Neustart"
                        className="text-xs text-[#8e8ea0] hover:text-white transition-colors px-2 py-1 rounded hover:bg-[#2a2a2a] disabled:opacity-40"
                      >
                        {restartingId === bot.id ? (
                          <span className="w-3 h-3 border border-white/30 border-t-white rounded-full animate-spin inline-block" />
                        ) : "↺"}
                      </button>
                      <button
                        onClick={() => handleDelete(bot.id, bot.bot_name)}
                        title="Löschen"
                        className="text-xs text-[#555] hover:text-[#ed4245] transition-colors px-2 py-1 rounded hover:bg-[#ed4245]/10"
                      >
                        🗑️
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

// ── Main Page ─────────────────────────────────────────────────────────────────
export default function AdminPage() {
  return (
    <AdminPasswordGate>
      <AdminContent />
    </AdminPasswordGate>
  );
}

function AdminContent() {
  const [keys, setKeys]         = useState<KeyEntry[]>([]);
  const [loading, setLoading]   = useState(true);
  const [name, setName]         = useState("");
  const [keyValue, setKeyValue] = useState(genKey());
  const [neverExpire, setNeverExpire] = useState(false);
  const [durationAmt, setDurationAmt] = useState("7");
  const [durationUnit, setDurationUnit] = useState("Tage");
  const [saving, setSaving]     = useState(false);
  const [saveMsg, setSaveMsg]   = useState("");
  const [saveErr, setSaveErr]   = useState("");
  const [newCreated, setNewCreated] = useState<{ key_value: string; name: string } | null>(null);
  const [copied, setCopied]     = useState(false);

  async function loadKeys() {
    setLoading(true);
    try {
      const r = await fetch("/api/backend/access-keys");
      if (r.ok) setKeys(await r.json());
    } catch {}
    setLoading(false);
  }

  useEffect(() => { loadKeys(); }, []);

  async function createKey(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim() || !keyValue.trim()) return;
    setSaving(true);
    setSaveErr("");
    setSaveMsg("");
    setNewCreated(null);
    try {
      const duration = neverExpire ? null : toDurationHours(durationAmt, durationUnit);
      const r = await fetch("/api/backend/access-keys", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim(), key_value: keyValue.trim(), duration_hours: duration }),
      });
      const d = await r.json();
      if (r.ok) {
        setNewCreated({ key_value: d.key_value, name: d.name });
        setSaveMsg("Key erfolgreich erstellt!");
        setName("");
        setKeyValue(genKey());
        loadKeys();
      } else {
        setSaveErr(d.detail || "Fehler beim Erstellen.");
      }
    } catch { setSaveErr("Verbindungsfehler."); }
    setSaving(false);
  }

  async function deleteKey(id: number, keyName: string) {
    if (!confirm(`Key "${keyName}" wirklich löschen?`)) return;
    const r = await fetch(`/api/backend/access-keys/${id}`, { method: "DELETE" });
    if (r.ok) loadKeys();
  }

  return (
    <div className="min-h-screen bg-[#0D0D0D]">
      {/* Header */}
      <header className="border-b border-[#1f1f1f] px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link href="/dashboard" className="text-[#8e8ea0] hover:text-white transition-colors text-sm">
            ← Dashboard
          </Link>
          <span className="text-[#2a2a2a]">|</span>
          <h1 className="text-lg font-bold text-white">Admin-Panel</h1>
        </div>
        <Link
          href="/dashboard/bots"
          className="text-xs text-[#8e8ea0] hover:text-white transition-colors border border-[#2a2a2a] hover:border-[#444] px-3 py-1.5 rounded-lg"
        >
          🤖 Bot-Verwaltung
        </Link>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8 space-y-10">

        {/* ── Bot-Übersicht ── */}
        <BotsSection />

        {/* ── Trennlinie ── */}
        <div className="border-t border-[#1f1f1f]" />

        {/* ── Key erstellen ── */}
        <section>
          <h2 className="text-sm font-bold text-white uppercase tracking-wider mb-4">🔑 Access-Keys</h2>
          <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-6">
            <form onSubmit={createKey} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-[#8e8ea0] mb-1 block font-semibold uppercase tracking-wider">Name / Beschreibung</label>
                  <input
                    value={name}
                    onChange={e => setName(e.target.value)}
                    placeholder="z.B. Admin-Zugang"
                    className="w-full bg-[#111] border border-[#2a2a2a] rounded-xl px-4 py-2.5 text-white text-sm focus:border-[#5865F2] outline-none"
                  />
                </div>
                <div>
                  <label className="text-xs text-[#8e8ea0] mb-1 block font-semibold uppercase tracking-wider">Ablauf</label>
                  <label className="flex items-center gap-2 mb-2 cursor-pointer select-none w-fit">
                    <div
                      onClick={() => setNeverExpire(p => !p)}
                      className={`w-9 h-5 rounded-full transition-colors flex items-center px-0.5 cursor-pointer ${neverExpire ? "bg-[#3ba55c]" : "bg-[#333]"}`}
                    >
                      <div className={`w-4 h-4 bg-white rounded-full shadow transition-transform ${neverExpire ? "translate-x-4" : "translate-x-0"}`} />
                    </div>
                    <span className="text-xs text-[#8e8ea0]">Läuft nie ab</span>
                  </label>
                  {!neverExpire && (
                    <div className="flex gap-2">
                      <input
                        type="number"
                        min="1"
                        value={durationAmt}
                        onChange={e => setDurationAmt(e.target.value)}
                        className="w-24 bg-[#111] border border-[#2a2a2a] rounded-xl px-3 py-2.5 text-white text-sm focus:border-[#5865F2] outline-none"
                        placeholder="7"
                      />
                      <select
                        value={durationUnit}
                        onChange={e => setDurationUnit(e.target.value)}
                        className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-xl px-3 py-2.5 text-white text-sm focus:border-[#5865F2] outline-none"
                      >
                        {UNIT_OPTIONS.map(o => (
                          <option key={o.label} value={o.label}>{o.label}</option>
                        ))}
                      </select>
                    </div>
                  )}
                  {!neverExpire && durationAmt && (
                    <p className="text-xs text-[#555] mt-1">
                      ≈ {(() => {
                        const h = toDurationHours(durationAmt, durationUnit);
                        if (!h) return "—";
                        if (h < 1) return `${Math.round(h * 60)} Minuten`;
                        if (h < 24) return `${h} Stunden`;
                        const d = Math.floor(h / 24), rem = Math.round(h % 24);
                        return rem > 0 ? `${d} Tage ${rem}h` : `${d} Tage`;
                      })()}
                    </p>
                  )}
                </div>
              </div>

              <div>
                <label className="text-xs text-[#8e8ea0] mb-1 block font-semibold uppercase tracking-wider">Key-Wert</label>
                <div className="flex gap-2">
                  <input
                    value={keyValue}
                    onChange={e => setKeyValue(e.target.value)}
                    className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-xl px-4 py-2.5 text-white text-sm font-mono focus:border-[#5865F2] outline-none"
                  />
                  <button
                    type="button"
                    onClick={() => setKeyValue(genKey())}
                    className="px-4 py-2.5 bg-[#232323] hover:bg-[#2a2a2a] border border-[#2a2a2a] rounded-xl text-sm text-[#8e8ea0] transition-colors whitespace-nowrap"
                  >
                    🎲 Zufällig
                  </button>
                </div>
                <p className="text-xs text-[#555] mt-1">Mindestens 4 Zeichen. Dieser Wert wird beim Zugang eingegeben.</p>
              </div>

              {saveMsg && (
                <div className="flex items-center gap-2 bg-[#3ba55c]/10 border border-[#3ba55c]/30 rounded-lg px-4 py-2.5 text-[#3ba55c] text-sm">
                  ✅ {saveMsg}
                </div>
              )}
              {saveErr && (
                <div className="flex items-center gap-2 bg-[#ed4245]/10 border border-[#ed4245]/30 rounded-lg px-4 py-2.5 text-[#ed4245] text-sm">
                  ⚠ {saveErr}
                </div>
              )}

              <button
                type="submit"
                disabled={saving || !name.trim() || !keyValue.trim()}
                className="bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-40 text-white font-semibold px-6 py-2.5 rounded-xl text-sm transition-colors"
              >
                {saving ? "Erstellt…" : "✚ Key erstellen"}
              </button>
            </form>

            {newCreated && (
              <div className="mt-4 bg-[#faa61a]/10 border border-[#faa61a]/40 rounded-xl p-4 space-y-2">
                <p className="text-xs font-bold text-[#faa61a] uppercase tracking-wider">⚠ Key nur jetzt sichtbar — danach maskiert</p>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-[#111] border border-[#2a2a2a] rounded-lg px-3 py-2 text-white text-sm font-mono break-all">
                    {newCreated.key_value}
                  </code>
                  <button
                    onClick={() => { navigator.clipboard.writeText(newCreated.key_value); setCopied(true); setTimeout(() => setCopied(false), 2000); }}
                    className="px-3 py-2 bg-[#2a2a2a] hover:bg-[#333] rounded-lg text-xs text-white transition-colors whitespace-nowrap"
                  >
                    {copied ? "✅ Kopiert" : "📋 Kopieren"}
                  </button>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* ── Aktive Keys ── */}
        <section>
          <h2 className="text-sm font-bold text-white uppercase tracking-wider mb-4">Aktive Keys</h2>
          <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl overflow-hidden">
            {loading ? (
              <div className="py-12 text-center text-[#8e8ea0] text-sm">Lädt…</div>
            ) : keys.length === 0 ? (
              <div className="py-12 text-center text-[#8e8ea0] text-sm">
                <p>Noch keine Keys vorhanden.</p>
                <p className="text-xs mt-1">Erstelle oben deinen ersten Key.</p>
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-[#2a2a2a] text-[#8e8ea0] text-xs uppercase tracking-wider">
                    <th className="text-left px-5 py-3">Name</th>
                    <th className="text-left px-5 py-3 hidden sm:table-cell">Key</th>
                    <th className="text-left px-5 py-3 hidden md:table-cell">Erstellt</th>
                    <th className="text-left px-5 py-3">Läuft ab</th>
                    <th className="text-left px-5 py-3 hidden lg:table-cell">Letzter Zugriff</th>
                    <th className="px-5 py-3" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1f1f1f]">
                  {keys.map(k => {
                    const exp = expLabel(k.expires_at);
                    return (
                      <tr key={k.id} className="hover:bg-[#1a1a1a] transition-colors">
                        <td className="px-5 py-3 font-medium text-white">{k.name}</td>
                        <td className="px-5 py-3 hidden sm:table-cell font-mono text-[#8e8ea0] text-xs">{k.key_masked}</td>
                        <td className="px-5 py-3 hidden md:table-cell text-[#8e8ea0] text-xs">{fmtDate(k.created_at)}</td>
                        <td className={`px-5 py-3 text-xs font-semibold ${exp.color}`}>{exp.text}</td>
                        <td className="px-5 py-3 hidden lg:table-cell text-[#8e8ea0] text-xs">{fmtDate(k.last_used_at)}</td>
                        <td className="px-5 py-3 text-right">
                          <button
                            onClick={() => deleteKey(k.id, k.name)}
                            className="text-xs text-[#555] hover:text-[#ed4245] transition-colors px-2 py-1 rounded hover:bg-[#ed4245]/10"
                          >
                            🗑️ Löschen
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </section>

        {/* ── Info ── */}
        <section className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-5 text-xs text-[#8e8ea0] space-y-1">
          <p className="font-semibold text-[#8e8ea0] uppercase tracking-wider text-[10px] mb-2">Info</p>
          <p>• Keys werden beim Öffnen des Dashboards überprüft. Abgelaufene Keys werden automatisch abgewiesen.</p>
          <p>• Der Key-Wert wird nach der Erstellung maskiert und kann nicht mehr eingesehen werden.</p>
          <p>• Das Löschen eines Keys deaktiviert ihn sofort — eingeloggte Nutzer werden beim nächsten Laden abgemeldet.</p>
        </section>
      </main>
    </div>
  );
}
