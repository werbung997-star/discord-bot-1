import discord
from discord.ext import commands
from database.connection import init_db
from bot.config import DISCORD_TOKEN, COGS
import logging
import os

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("bot")


class AIOBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None,
            case_insensitive=True,
        )

    async def setup_hook(self):
        logger.info("Initialisiere Datenbank...")
        await init_db()

        for cog in COGS:
            try:
                await self.load_extension(cog)
                logger.info(f"Cog geladen: {cog}")
            except Exception as e:
                logger.error(f"Fehler beim Laden von {cog}: {e}")

        await self.tree.sync()
        logger.info("Slash-Commands synchronisiert.")

    async def on_ready(self):
        logger.info(f"Bot bereit: {self.user} (ID: {self.user.id})")
        logger.info(f"Verbunden mit {len(self.guilds)} Server(n).")

        # Activity aus Env-Vars setzen (gesetzt von bot_manager.py)
        activity_type = os.getenv("BOT_ACTIVITY_TYPE", "playing").lower()
        activity_text = os.getenv("BOT_ACTIVITY_TEXT", "")

        activity = None
        if activity_text:
            if activity_type == "playing":
                activity = discord.Game(name=activity_text)
            elif activity_type == "watching":
                activity = discord.Activity(type=discord.ActivityType.watching, name=activity_text)
            elif activity_type == "listening":
                activity = discord.Activity(type=discord.ActivityType.listening, name=activity_text)
            elif activity_type == "streaming":
                activity = discord.Streaming(name=activity_text, url="https://twitch.tv/placeholder")
            elif activity_type == "competing":
                activity = discord.Activity(type=discord.ActivityType.competing, name=activity_text)

        if activity:
            await self.change_presence(activity=activity, status=discord.Status.online)
            logger.info(f"Activity gesetzt: {activity_type} '{activity_text}'")

    async def on_command_error(self, ctx: commands.Context, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("Du hast keine Berechtigung fur diesen Befehl.", ephemeral=True)
        elif isinstance(error, commands.CommandNotFound):
            pass
        else:
            logger.error(f"Fehler: {error}")


async def run_bot():
    bot = AIOBot()
    async with bot:
        await bot.start(DISCORD_TOKEN)
