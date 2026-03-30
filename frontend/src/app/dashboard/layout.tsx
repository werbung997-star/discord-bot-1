"use client";
import { usePathname } from "next/navigation";
import KeyGate from "@/components/KeyGate";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  // Admin-Seite hat eigene Passwort-Gate (1234) – kein KeyGate nötig
  if (pathname?.startsWith("/dashboard/admin")) {
    return <>{children}</>;
  }
  return <KeyGate>{children}</KeyGate>;
}
