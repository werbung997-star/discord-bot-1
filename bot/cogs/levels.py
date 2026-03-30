import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from database.connection import AsyncSessionLocal
from database.models import UserLevel
from bot.utils.helpers import get_guild_settings, xp_for_level, level_from_xp
from bot.utils.placeholders import parse_placeholders
from datetime import datetime, timedelta


class Levels(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._cooldowns: dict[tuple, datetime] = {}

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        settings = await get_guild_settings(message.guild.id)
        if not settings.levels_enabled:
            return

        key = (message.guild.id, message.author.id)
        cooldown = settings.xp_cooldown or 60
        now = datetime.utcnow()

        if key in self._cooldowns and (now - self._cooldowns[key]).total_seconds() < cooldown:
            return

        self._cooldowns[key] = now
        xp_gain = settings.xp_per_message or 15

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserLevel).where(UserLevel.guild_id == message.guild.id, UserLevel.user_id == message.author.id)
            )
            user_level = result.scalar_one_or_none()

            if not user_level:
                user_level = UserLevel(guild_id=message.guild.id, user_id=message.author.id, xp=0, level=0)
                session.add(user_level)

            old_level = user_level.level
            user_level.xp += xp_gain
            new_level = level_from_xp(user_level.xp)
            user_level.level = new_level
            user_level.last_xp_at = now
            await session.commit()

        if new_level > old_level:
            await self._send_levelup(message, new_level, settings)

    async def _send_levelup(self, message: discord.Message, new_level: int, settings):
        if not settings.levels_channel:
            channel = message.channel
        else:
            channel = message.guild.get_channel(settings.levels_channel) or message.channel

        text = parse_placeholders(
            settings.levels_message or "GG {user.mention}! Du bist jetzt Level **{level}**!",
            message.author, message.guild,
        ).replace("{level}", str(new_level))

        embed = discord.Embed(description=text, color=discord.Color(0x5865F2))
        await channel.send(embed=embed)

    @app_commands.command(name="rank", description="Zeigt deinen Rang")
    async def rank(self, interaction: discord.Interaction, member: discord.Member = None):
        target = member or interaction.user
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserLevel).where(UserLevel.guild_id == interaction.guild.id, UserLevel.user_id == target.id)
            )
            ul = result.scalar_one_or_none()

        if not ul:
            await interaction.response.send_message(f"{target.mention} hat noch keine XP gesammelt.", ephemeral=True)
            return

        next_xp = xp_for_level(ul.level + 1)
        embed = discord.Embed(title=f"Rang: {target.display_name}", color=discord.Color(0x5865F2))
        embed.add_field(name="Level", value=str(ul.level))
        embed.add_field(name="XP", value=f"{ul.xp} / {next_xp}")
        embed.set_thumbnail(url=target.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="XP-Rangliste")
    async def leaderboard(self, interaction: discord.Interaction):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(UserLevel).where(UserLevel.guild_id == interaction.guild.id).order_by(UserLevel.xp.desc()).limit(10)
            )
            rows = result.scalars().all()

        if not rows:
            await interaction.response.send_message("Noch keine Rangliste.", ephemeral=True)
            return

        embed = discord.Embed(title="XP Rangliste", color=discord.Color(0x5865F2))
        for i, row in enumerate(rows, 1):
            member = interaction.guild.get_member(row.user_id)
            name = member.display_name if member else f"<@{row.user_id}>"
            embed.add_field(name=f"#{i} {name}", value=f"Level {row.level} • {row.xp} XP", inline=False)
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Levels(bot))
