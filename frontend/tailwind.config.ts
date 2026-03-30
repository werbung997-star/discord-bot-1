import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "bg-primary":  "#0D0D0D",
        "bg-card":     "#161616",
        "bg-sidebar":  "#111111",
        "bg-hover":    "#1e1e1e",
        "border-muted":"#2a2a2a",
        "discord":     "#5865F2",
        "discord-h":   "#4752C4",
        "text-muted":  "#888888",
        "success":     "#57F287",
        "warning":     "#FEE75C",
        "danger":      "#ED4245",
      },
      fontFamily: { sans: ["Inter", "sans-serif"] },
      animation: {
        "fade-in": "fadeIn 0.2s ease-out",
        "slide-in": "slideIn 0.2s ease-out",
      },
      keyframes: {
        fadeIn:  { from: { opacity: "0" }, to: { opacity: "1" } },
        slideIn: { from: { opacity: "0", transform: "translateY(-8px)" }, to: { opacity: "1", transform: "translateY(0)" } },
      },
    },
  },
  plugins: [],
};

export default config;
