"use client";

interface Props {
  message: string;
  type: "success" | "error";
}

export default function Toast({ message, type }: Props) {
  return (
    <div
      className={`fixed bottom-6 right-6 px-5 py-3 rounded-xl font-medium text-sm shadow-lg z-50 animate-in fade-in slide-in-from-bottom-2 ${
        type === "success"
          ? "bg-[#43b581] text-white"
          : "bg-[#ed4245] text-white"
      }`}
    >
      {message}
    </div>
  );
}
