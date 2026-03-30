import discord
import json
import os
from discord.ext import commands, tasks
from discord import app_commands
from bot.utils.helpers import get_guild_settings
import itertools

_IPC_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "bot_ipc.json")

def _read_ipc() -> dict:
    try:
        with open(_IPC_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def _write_ipc(data: dict):
    tmp = _IPC_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, _IPC_FILE)


class StatusManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._cycles: dict[int, itertools.cycle] = {}
        self.rotate_status.start()
        self.check_ipc.start()

    def cog_unload(self):
        self.rotate_status.cancel()
        self.check_ipc.cancel()

    # ── IPC: Status-Befehle vom Dashboard ────────────────────────────────────
    @tasks.loop(seconds=10)
    async def check_ipc(self):
        ipc = _read_ipc()
        desired = ipc.get("desired_status")
        if not desired:
            return
        status_map = {
            "online":    discord.Status.online,
            "idle":      discord.Status.idle,
            "dnd":       discord.Status.dnd,
            "invisible": discord.Status.invisible,
        }
        if desired not in status_map:
            return
        # Befehl ausführen und aus IPC-Datei löschen
        await self.bot.change_presence(status=status_map[desired])
        ipc.pop("desired_status", None)
        ipc.pop("desired_status_ts", None)
        _write_ipc(ipc)

    @check_ipc.before_loop
    async def before_check_ipc(self):
        await self.bot.wait_until_ready()

    # ── Status-Rotation ───────────────────────────────────────────────────────
    @tasks.loop(seconds=30)
    async def rotate_status(self):
        settings_map: dict[int, list] = {}
        for guild in self.bot.guilds:
            settings = await get_guild_settings(guild.id)
            if settings.status_enabled and settings.status_rotation:
                settings_map[guild.id] = settings.status_rotation

        if not settings_map:
            return

        all_entries: list[dict] = []
        for entries in settings_map.values():
            all_entries.extend(entries)

        if not all_entries:
            return

        if not hasattr(self, "_global_cycle") or self._cycle_entries != all_entries:
            self._cycle_entries = all_entries
            self._global_cycle = itertools.cycle(all_entries)

        entry = next(self._global_cycle)
        activity_type_map = {
            "playing":   discord.ActivityType.playing,
            "watching":  discord.ActivityType.watching,
            "listening": discord.ActivityType.listening,
            "streaming": discord.ActivityType.streaming,
            "competing": discord.ActivityType.competing,
        }
        atype = activity_type_map.get(entry.get("type", "playing"), discord.ActivityType.playing)
        name = entry.get("name", "Discord")

        if atype == discord.ActivityType.streaming:
            activity = discord.Streaming(name=name, url=entry.get("url", "https://twitch.tv/"))
        else:
            activity = discord.Activity(type=atype, name=name)

        status_str = entry.get("status", "online")
        status_map = {
            "online":    discord.Status.online,
            "idle":      discord.Status.idle,
            "dnd":       discord.Status.dnd,
            "invisible": discord.Status.invisible,
        }
        status = status_map.get(status_str, discord.Status.online)
        await self.bot.change_presence(activity=activity, status=status)

    @rotate_status.before_loop
    async def before_rotate(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="setbio", description="Setzt den Bot-Status manuell")
    @app_commands.default_permissions(administrator=True)
    async def setbio(self, interaction: discord.Interaction, status_type: str, name: str):
        amap = {
            "playing":   discord.ActivityType.playing,
            "watching":  discord.ActivityType.watching,
            "listening": discord.ActivityType.listening,
        }
        atype = amap.get(status_type.lower(), discord.ActivityType.playing)
        await self.bot.change_presence(activity=discord.Activity(type=atype, name=name))
        await interaction.response.send_message(f"Status auf `{status_type}: {name}` gesetzt.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(StatusManager(bot))
