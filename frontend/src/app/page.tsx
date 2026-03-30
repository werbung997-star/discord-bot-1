import Link from "next/link";

export default function HomePage({
  searchParams,
}: {
  searchParams: { error?: string };
}) {
  const errorMessages: Record<string, string> = {
    access_denied: "Login abgebrochen.",
    invalid_state: "Sicherheitsfehler. Bitte erneut versuchen.",
    auth_failed: "Authentifizierung fehlgeschlagen.",
    missing_params: "Ungültige OAuth-Antwort.",
  };
  const errMsg = searchParams.error ? (errorMessages[searchParams.error] ?? "Unbekannter Fehler.") : null;

  return (
    <main className="flex flex-col items-center justify-center min-h-screen gap-8 px-4">
      <div className="flex flex-col items-center gap-4 text-center">
        <div className="w-20 h-20 rounded-full bg-[#5865F2] flex items-center justify-center text-4xl font-bold select-none">
          A
        </div>
        <h1 className="text-4xl font-bold">AIO Bot Dashboard</h1>
        <p className="text-[#8e8ea0] max-w-sm">
          Verwalte deinen Discord-Server — Moderation, Logs, Tickets, Levels und mehr.
        </p>
      </div>

      {errMsg && (
        <div className="bg-[#ed4245]/20 border border-[#ed4245] text-[#ed4245] rounded-lg px-4 py-3 text-sm">
          {errMsg}
        </div>
      )}

      <a
        href="/api/auth/login"
        className="flex items-center gap-3 bg-[#5865F2] hover:bg-[#4752c4] transition-colors px-6 py-3 rounded-xl font-semibold text-white text-lg"
      >
        <svg width="20" height="20" viewBox="0 0 71 55" fill="white" xmlns="http://www.w3.org/2000/svg">
          <path d="M60.1 4.9A58.5 58.5 0 0 0 45.5.4a40.7 40.7 0 0 0-1.8 3.7 54.1 54.1 0 0 0-16.3 0A40.1 40.1 0 0 0 25.6.4 58.4 58.4 0 0 0 11 4.9C1.6 19.2-.9 33.1.3 46.8A59 59 0 0 0 18.1 55a44.3 44.3 0 0 0 3.8-6.2 38.3 38.3 0 0 1-6-2.9l1.5-1.1c11.6 5.4 24.1 5.4 35.5 0l1.5 1.1a38.3 38.3 0 0 1-6 2.9A44.5 44.5 0 0 0 52.2 55a59 59 0 0 0 17.8-8.3c1.4-15.9-2.4-29.6-9.9-41.8ZM23.7 38.3c-3.5 0-6.4-3.2-6.4-7.2s2.8-7.2 6.4-7.2 6.5 3.2 6.4 7.2c0 4-2.8 7.2-6.4 7.2Zm23.6 0c-3.5 0-6.4-3.2-6.4-7.2s2.8-7.2 6.4-7.2 6.5 3.2 6.4 7.2c0 4-2.8 7.2-6.4 7.2Z"/>
        </svg>
        Mit Discord anmelden
      </a>
    </main>
  );
}
