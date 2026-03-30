"use client";

interface Props {
  message: string;
}

export default function EmbedPreview({ message }: Props) {
  if (!message.trim()) return null;

  const preview = message
    .replace(/\{user\.mention\}/g, "@Nutzer")
    .replace(/\{user\}/g, "Nutzer#1234")
    .replace(/\{server\}/g, "Dein Server")
    .replace(/\{memberCount\}/g, "1.234")
    .replace(/\{level\}/g, "5");

  return (
    <div className="mt-3 bg-[#1e1f22] rounded-lg p-4 border-l-4 border-[#5865F2]">
      <p className="text-xs text-[#8e8ea0] mb-1 font-semibold uppercase tracking-wide">Vorschau</p>
      <p className="text-sm text-white whitespace-pre-wrap">{preview}</p>
    </div>
  );
}
