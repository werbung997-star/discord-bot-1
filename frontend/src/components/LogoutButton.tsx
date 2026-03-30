"use client";
import { useRouter } from "next/navigation";

export default function LogoutButton() {
  const router = useRouter();

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/");
  }

  return (
    <button
      onClick={handleLogout}
      className="text-sm text-[#8e8ea0] hover:text-white bg-[#161616] hover:bg-[#1f1f1f] border border-[#2a2a2a] px-3 py-1.5 rounded-lg transition-colors"
    >
      Abmelden
    </button>
  );
}
