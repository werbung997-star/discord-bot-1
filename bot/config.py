import os
from dotenv import load_dotenv

# override=False: bestehende Env-Vars (vom Bot-Manager gesetzt) werden NICHT überschrieben
load_dotenv("dev.env", override=False)

DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
DISCORD_CLIENT_ID: int = int(os.getenv("DISCORD_CLIENT_ID", "0"))
DISCORD_CLIENT_SECRET: str = os.getenv("DISCORD_CLIENT_SECRET", "")

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./bot_data.db")

YOUTUBE_API_KEY: str = os.getenv("YOUTUBE_API_KEY", "")
TWITCH_CLIENT_ID: str = os.getenv("TWITCH_CLIENT_ID", "")
TWITCH_CLIENT_SECRET: str = os.getenv("TWITCH_CLIENT_SECRET", "")

COGS = [
    "bot.cogs.moderation",
    "bot.cogs.automod",
    "bot.cogs.join_leave",
    "bot.cogs.auto_reply",
    "bot.cogs.roles",
    "bot.cogs.tickets",
    "bot.cogs.levels",
    "bot.cogs.giveaways",
    "bot.cogs.vouches",
    "bot.cogs.polls",
    "bot.cogs.logs",
    "bot.cogs.status_manager",
    "bot.cogs.social_notify",
    "bot.cogs.team_tools",
    "bot.cogs.invite_tracker",
]
