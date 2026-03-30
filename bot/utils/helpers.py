import discord
from discord.ext import commands
from sqlalchemy import select
from database.connection import AsyncSessionLocal
from database.models import GuildSettings


async def get_guild_settings(guild_id: int) -> GuildSettings:
    from sqlalchemy.orm import make_transient
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GuildSettings).where(GuildSettings.id == guild_id))
        settings = result.scalar_one_or_none()
        if not settings:
            settings = GuildSettings(id=guild_id)
            session.add(settings)
            await session.commit()
            await session.refresh(settings)
        # Objekt aus Session lösen damit Felder außerhalb der Session lesbar bleiben
        session.expunge(settings)
        make_transient(settings)
        return settings


async def update_guild_settings(guild_id: int, **kwargs):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GuildSettings).where(GuildSettings.id == guild_id))
        settings = result.scalar_one_or_none()
        if not settings:
            settings = GuildSettings(id=guild_id, **kwargs)
            session.add(settings)
        else:
            for key, value in kwargs.items():
                setattr(settings, key, value)
        await session.commit()


def format_duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        return f"{seconds // 60}m"
    elif seconds < 86400:
        return f"{seconds // 3600}h"
    else:
        return f"{seconds // 86400}d"


def parse_duration(text: str) -> int:
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    text = text.strip().lower()
    if text[-1] in units:
        try:
            return int(text[:-1]) * units[text[-1]]
        except ValueError:
            return 0
    try:
        return int(text)
    except ValueError:
        return 0


def xp_for_level(level: int) -> int:
    return int(100 * (level ** 1.5))


def level_from_xp(xp: int) -> int:
    level = 0
    while xp >= xp_for_level(level + 1):
        level += 1
    return level


def mod_embed(title: str, description: str, color: discord.Color = discord.Color.red()) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color)
    return embed
