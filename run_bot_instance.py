"""
run_bot_instance.py — Startet eine einzelne Bot-Instanz.
Wird vom BotProcessManager als Subprocess gestartet.
Benötigte Env-Vars: DISCORD_TOKEN, DATABASE_URL, BOT_INSTANCE_ID
"""
import asyncio
import os
import sys

# Projekt-Root ins sys.path eintragen
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

# Env-Vars müssen gesetzt sein (vom BotProcessManager)
if not os.getenv("DISCORD_TOKEN"):
    print("[ERROR] DISCORD_TOKEN ist nicht gesetzt!", flush=True)
    sys.exit(1)

from bot.main import run_bot

if __name__ == "__main__":
    bot_id = os.getenv("BOT_INSTANCE_ID", "unknown")
    print(f"[BotInstance {bot_id}] Starte Bot...", flush=True)
    asyncio.run(run_bot())
