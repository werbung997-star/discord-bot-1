"""
bot_manager.py — Verwaltet laufende Bot-Instanzen als Subprozesse.

Fix 1: stop() tötet Prozess auch via PID-File wenn er nicht im _processes dict ist
        (= nach Backend-Neustart zuverlässig)
Fix 2: Hosted-Bots nutzen die HAUPT-Datenbank, damit Module/Einstellungen funktionieren
"""
import base64
import hashlib
import json
import logging
import os
import signal
import subprocess
import sys
from typing import Optional

import psutil
from cryptography.fernet import Fernet
from sqlalchemy import select, update as squpdate

logger = logging.getLogger("bot_manager")

ROOT_DIR        = os.path.dirname(os.path.abspath(__file__))
INSTANCE_SCRIPT = os.path.join(ROOT_DIR, "run_bot_instance.py")
HOSTED_BOTS_DIR = os.path.join(ROOT_DIR, "hosted_bots")


# ─── Token-Verschlüsselung ────────────────────────────────────────────────────

def _get_fernet() -> Fernet:
    secret = os.getenv("DASHBOARD_SECRET_KEY", "changeme_default_key_32bytes!!!!")
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
    return Fernet(key)


def encrypt_token(token: str) -> str:
    return _get_fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted: str) -> str:
    return _get_fernet().decrypt(encrypted.encode()).decode()


# ─── PID-File Hilfsfunktionen ─────────────────────────────────────────────────

def _pid_file(bot_id: int) -> str:
    return os.path.join(HOSTED_BOTS_DIR, str(bot_id), "bot.pid")

def _write_pid(bot_id: int, pid: int) -> None:
    path = _pid_file(bot_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(str(pid))

def _read_pid(bot_id: int) -> Optional[int]:
    try:
        with open(_pid_file(bot_id)) as f:
            return int(f.read().strip())
    except Exception:
        return None

def _delete_pid(bot_id: int) -> None:
    try:
        os.remove(_pid_file(bot_id))
    except Exception:
        pass

def _kill_pid(pid: int) -> None:
    """Tötet einen Prozess anhand seiner PID (plattformunabhängig via psutil)."""
    try:
        proc = psutil.Process(pid)
        # Auch alle Kindprozesse beenden
        children = proc.children(recursive=True)
        for child in children:
            try:
                child.terminate()
            except psutil.NoSuchProcess:
                pass
        proc.terminate()
        _, still_alive = psutil.wait_procs([proc] + children, timeout=5)
        for p in still_alive:
            try:
                p.kill()
            except psutil.NoSuchProcess:
                pass
        logger.info(f"PID {pid} beendet")
    except psutil.NoSuchProcess:
        logger.debug(f"PID {pid} existiert nicht mehr")
    except Exception as e:
        logger.warning(f"Fehler beim Beenden von PID {pid}: {e}")


# ─── Process Manager ─────────────────────────────────────────────────────────

class BotProcessManager:
    """Singleton-Manager für alle laufenden Bot-Prozesse."""

    def __init__(self):
        self._processes: dict[int, subprocess.Popen] = {}

    def start(self, bot_id: int, token: str, activity_type: str = "playing", activity_text: str = "") -> int:
        """Startet einen Bot-Prozess. Gibt PID zurück."""
        # Zuerst stoppen (alten Prozess beenden falls vorhanden)
        self.stop(bot_id)

        bot_dir = os.path.join(HOSTED_BOTS_DIR, str(bot_id))
        os.makedirs(bot_dir, exist_ok=True)

        # FIX: Hauptdatenbank verwenden statt isolierter Bot-DB
        # Alle Guild-Queries sind nach guild_id gefiltert, daher kein Konflikt
        main_db = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{ROOT_DIR}/bot_data.db")

        env = os.environ.copy()
        env["DISCORD_TOKEN"]     = token
        env["DATABASE_URL"]      = main_db   # ← Haupt-DB statt hosted_bots/{id}/bot_data.db
        env["BOT_INSTANCE_ID"]   = str(bot_id)
        env["BOT_ACTIVITY_TYPE"] = activity_type or "playing"
        env["BOT_ACTIVITY_TEXT"] = activity_text or ""

        log_path = os.path.join(bot_dir, "bot.log")
        log_file = open(log_path, "a", encoding="utf-8")

        proc = subprocess.Popen(
            [sys.executable, INSTANCE_SCRIPT],
            env=env,
            cwd=ROOT_DIR,
            stdout=log_file,
            stderr=log_file,
        )
        self._processes[bot_id] = proc
        _write_pid(bot_id, proc.pid)
        logger.info(f"Bot {bot_id} gestartet mit PID {proc.pid}")
        return proc.pid

    def stop(self, bot_id: int) -> None:
        """Stoppt einen Bot-Prozess — zuverlässig auch nach Backend-Neustart."""
        # 1) Aus in-memory dict stoppen
        proc = self._processes.pop(bot_id, None)
        if proc is not None:
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

        # 2) FIX: Auch via gespeicherter PID stoppen (nach Backend-Neustart)
        pid = _read_pid(bot_id)
        if pid:
            _kill_pid(pid)
            _delete_pid(bot_id)

        logger.info(f"Bot {bot_id} gestoppt")

    def status(self, bot_id: int) -> str:
        """Gibt Status zurück: online / offline"""
        proc = self._processes.get(bot_id)
        if proc is not None:
            return "online" if proc.poll() is None else "error"

        # FIX: PID-File prüfen falls Prozess nicht im dict (nach Neustart)
        pid = _read_pid(bot_id)
        if pid:
            try:
                p = psutil.Process(pid)
                if p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                    return "online"
            except psutil.NoSuchProcess:
                _delete_pid(bot_id)
        return "offline"

    def get_pid(self, bot_id: int) -> Optional[int]:
        proc = self._processes.get(bot_id)
        if proc:
            return proc.pid
        return _read_pid(bot_id)

    def stop_all(self) -> None:
        for bot_id in list(self._processes.keys()):
            self.stop(bot_id)


# Globale Instanz
bot_manager = BotProcessManager()


# ─── Startup: Alle aktiven Bots aus DB wiederherstellen ──────────────────────

async def restore_bots_from_db() -> None:
    """Wird beim Backend-Start aufgerufen — startet alle 'online' Bots neu."""
    try:
        from database.connection import AsyncSessionLocal
        from database.models import HostedBot

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(HostedBot).where(HostedBot.status.in_(["online", "starting"]))
            )
            bots = result.scalars().all()

        for b in bots:
            # Prüfen ob Prozess bereits läuft (via PID-File)
            existing_pid = _read_pid(b.id)
            if existing_pid:
                try:
                    p = psutil.Process(existing_pid)
                    if p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                        # Prozess läuft noch → ins dict aufnehmen
                        logger.info(f"Bot {b.id} läuft bereits (PID={existing_pid}), übernehme")
                        # Einfach als "online" belassen, nicht neu starten
                        continue
                except psutil.NoSuchProcess:
                    _delete_pid(b.id)

            # Prozess läuft nicht → neu starten
            try:
                token = decrypt_token(b.token_enc)
                pid = bot_manager.start(
                    b.id,
                    token,
                    activity_type=b.activity_type or "playing",
                    activity_text=b.activity_text or "",
                )
                async with AsyncSessionLocal() as session:
                    await session.execute(
                        squpdate(HostedBot)
                        .where(HostedBot.id == b.id)
                        .values(status="online", pid=pid, error_msg=None)
                    )
                    await session.commit()
                logger.info(f"Bot {b.id} ({b.bot_name}) neu gestartet, PID={pid}")
            except Exception as e:
                logger.error(f"Fehler beim Wiederherstellen von Bot {b.id}: {e}")
                async with AsyncSessionLocal() as session:
                    await session.execute(
                        squpdate(HostedBot)
                        .where(HostedBot.id == b.id)
                        .values(status="error", error_msg=str(e))
                    )
                    await session.commit()
    except Exception as e:
        logger.error(f"restore_bots_from_db Fehler: {e}")
