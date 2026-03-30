from dotenv import load_dotenv
load_dotenv("dev.env")

import asyncio
import os
import sys

LOCK_FILE = "bot.lock"

def _acquire_lock():
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE) as f:
                old_pid = int(f.read().strip())
            try:
                os.kill(old_pid, 0)
                print(f"[FEHLER] Bot läuft bereits (PID {old_pid}). Beende alten Prozess...")
                os.kill(old_pid, 9)
            except (OSError, ProcessLookupError):
                pass
        except Exception:
            pass

    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))

def _release_lock():
    try:
        os.remove(LOCK_FILE)
    except Exception:
        pass

if __name__ == "__main__":
    _acquire_lock()
    try:
        from bot.main import run_bot
        asyncio.run(run_bot())
    finally:
        _release_lock()
