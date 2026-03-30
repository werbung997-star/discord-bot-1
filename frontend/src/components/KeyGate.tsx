"use client";

import { useEffect, useState } from "react";

const LS_KEY     = "dashboard_key";
const LS_EXPIRES = "dashboard_key_expires";
const LS_NAME    = "dashboard_key_name";

type State = "checking" | "valid" | "invalid";

interface KeyInfo {
  name: string;
  expires_at: string | null;
}

export default function KeyGate({ children }: { children: React.ReactNode }) {
  const [state, setState]       = useState<State>("checking");
  const [keyInput, setKeyInput] = useState("");
  const [error, setError]       = useState("");
  const [loading, setLoading]   = useState(false);
  const [keyInfo, setKeyInfo]   = useState<KeyInfo | null>(null);

  // Prüfe gespeicherten Key beim Laden
  useEffect(() => {
    const saved   = localStorage.getItem(LS_KEY);
    const expires = localStorage.getItem(LS_EXPIRES);

    // Lokale Ablaufprüfung (spart API-Call)
    if (expires) {
      const exp = new Date(expires);
      if (exp < new Date()) {
        localStorage.removeItem(LS_KEY);
        localStorage.removeItem(LS_EXPIRES);
        localStorage.removeItem(LS_NAME);
        setState("invalid");
        return;
      }
    }

    if (!saved) {
      setState("invalid");
      return;
    }

    // Gegen Backend validieren
    fetch("/api/backend/access-keys/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key: saved }),
    })
      .then(r => r.json())
      .then(d => {
        if (d.valid) {
          setKeyInfo({ name: d.name, expires_at: d.expires_at });
          if (d.expires_at) localStorage.setItem(LS_EXPIRES, d.expires_at);
          setState("valid");
        } else {
          localStorage.removeItem(LS_KEY);
          localStorage.removeItem(LS_EXPIRES);
          localStorage.removeItem(LS_NAME);
          setState("invalid");
        }
      })
      .catch(() => setState("invalid"));
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!keyInput.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/backend/access-keys/validate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key: keyInput.trim() }),
      });
      const d = await res.json();
      if (d.valid) {
        localStorage.setItem(LS_KEY, keyInput.trim());
        localStorage.setItem(LS_NAME, d.name || "");
        if (d.expires_at) localStorage.setItem(LS_EXPIRES, d.expires_at);
        else              localStorage.removeItem(LS_EXPIRES);
        setKeyInfo({ name: d.name, expires_at: d.expires_at });
        setState("valid");
        setKeyInput("");
      } else {
        const msgs: Record<string, string> = {
          not_found: "Ungültiger Key — bitte erneut versuchen.",
          expired:   "Dieser Key ist abgelaufen.",
          empty:     "Bitte einen Key eingeben.",
        };
        setError(msgs[d.reason] || "Ungültiger Key.");
      }
    } catch {
      setError("Verbindungsfehler — ist das Backend erreichbar?");
    }
    setLoading(false);
  }

  function formatExpiry(iso: string | null) {
    if (!iso) return "Läuft nie ab";
    const d = new Date(iso);
    const diff = d.getTime() - Date.now();
    if (diff < 0) return "Abgelaufen";
    const h = Math.floor(diff / 3_600_000);
    const m = Math.floor((diff % 3_600_000) / 60_000);
    if (h >= 24) return `${Math.floor(h / 24)}d ${h % 24}h`;
    if (h > 0)   return `${h}h ${m}m`;
    return `${m}m`;
  }

  // ── Ladescreen ──────────────────────────────────────────────────────────────
  if (state === "checking") {
    return (
      <div className="min-h-screen bg-[#0D0D0D] flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-[#5865F2] border-t-transparent rounded-full animate-spin" />
          <p className="text-[#8e8ea0] text-sm">Zugang wird geprüft…</p>
        </div>
      </div>
    );
  }

  // ── Key-Eingabe-Modal ────────────────────────────────────────────────────────
  if (state === "invalid") {
    return (
      <div className="min-h-screen bg-[#0D0D0D] flex items-center justify-center px-4">
        {/* Hintergrund-Muster */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-[#5865F2]/5 rounded-full blur-3xl" />
          <div className="absolute bottom-1/4 right-1/4 w-64 h-64 bg-[#5865F2]/3 rounded-full blur-3xl" />
        </div>

        <div className="relative w-full max-w-md">
          {/* Logo */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-[#5865F2]/15 border border-[#5865F2]/30 mb-4">
              <span className="text-3xl">🔐</span>
            </div>
            <h1 className="text-2xl font-bold text-white">AIO Dashboard</h1>
            <p className="text-[#8e8ea0] text-sm mt-1">Zugang mit Access-Key erforderlich</p>
          </div>

          {/* Formular-Karte */}
          <div className="bg-[#161616] border border-[#2a2a2a] rounded-2xl p-6 shadow-2xl">
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="text-xs text-[#8e8ea0] font-semibold uppercase tracking-wider block mb-2">
                  Access-Key
                </label>
                <input
                  type="password"
                  value={keyInput}
                  onChange={e => { setKeyInput(e.target.value); setError(""); }}
                  placeholder="Deinen Key hier eingeben…"
                  autoFocus
                  className="w-full bg-[#111] border border-[#2a2a2a] rounded-xl px-4 py-3 text-white text-sm font-mono placeholder-[#444] focus:border-[#5865F2] focus:outline-none transition-colors"
                />
              </div>

              {error && (
                <div className="flex items-center gap-2 bg-[#ed4245]/10 border border-[#ed4245]/30 rounded-lg px-4 py-2.5 text-[#ed4245] text-sm">
                  <span>⚠</span> {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading || !keyInput.trim()}
                className="w-full bg-[#5865F2] hover:bg-[#4752c4] disabled:opacity-40 text-white font-semibold py-3 rounded-xl transition-colors text-sm"
              >
                {loading ? (
                  <span className="flex items-center justify-center gap-2">
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Wird geprüft…
                  </span>
                ) : "Zugang bestätigen"}
              </button>
            </form>
          </div>

          <p className="text-center text-xs text-[#555] mt-4">
            Keys werden unter <code className="text-[#8e8ea0]">/dashboard/admin</code> verwaltet
          </p>
        </div>
      </div>
    );
  }

  // ── Gültig: Kinder + Expiry-Badge ──────────────────────────────────────────
  return (
    <>
      {keyInfo && (
        <div className="fixed bottom-4 right-4 z-50">
          <div className="flex items-center gap-2 bg-[#161616] border border-[#2a2a2a] rounded-full px-3 py-1.5 shadow-lg text-xs text-[#8e8ea0]">
            <span className="w-1.5 h-1.5 rounded-full bg-[#3ba55c]" />
            <span className="text-[#3ba55c] font-semibold">{keyInfo.name}</span>
            <span>·</span>
            <span>{formatExpiry(keyInfo.expires_at)}</span>
            <button
              onClick={() => {
                localStorage.removeItem(LS_KEY);
                localStorage.removeItem(LS_EXPIRES);
                localStorage.removeItem(LS_NAME);
                setState("invalid");
              }}
              className="ml-1 text-[#555] hover:text-[#ed4245] transition-colors font-bold"
              title="Key abmelden"
            >
              ×
            </button>
          </div>
        </div>
      )}
      {children}
    </>
  );
}
