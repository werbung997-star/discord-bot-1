import discord
from discord.ext import commands, tasks
from discord import app_commands
from sqlalchemy import select
from database.connection import AsyncSessionLocal
from database.models import Giveaway, GiveawayEntry
from bot.utils.helpers import parse_duration
from datetime import datetime, timedelta
import random


class GiveawayEntryView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Teilnehmen 🎉", style=discord.ButtonStyle.success, custom_id="giveaway_enter")
    async def enter(self, interaction: discord.Interaction, button: discord.ui.Button):
        async with AsyncSessionLocal() as session:
            ga_result = await session.execute(
                select(Giveaway).where(Giveaway.message_id == interaction.message.id, Giveaway.ended == False)
            )
            ga = ga_result.scalar_one_or_none()

            if not ga:
                await interaction.response.send_message("Dieses Giveaway ist beendet.", ephemeral=True)
                return

            entry_result = await session.execute(
                select(GiveawayEntry).where(GiveawayEntry.giveaway_id == ga.id, GiveawayEntry.user_id == interaction.user.id)
            )
            existing = entry_result.scalar_one_or_none()

            if existing:
                await interaction.response.send_message("Du nimmst bereits teil!", ephemeral=True)
                return

            session.add(GiveawayEntry(giveaway_id=ga.id, user_id=interaction.user.id))
            await session.commit()

        await interaction.response.send_message("Du nimmst jetzt am Giveaway teil!", ephemeral=True)


class Giveaways(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.add_view(GiveawayEntryView())
        self.check_giveaways.start()

    def cog_unload(self):
        self.check_giveaways.cancel()

    @tasks.loop(seconds=30)
    async def check_giveaways(self):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Giveaway).where(Giveaway.ended == False, Giveaway.ends_at <= datetime.utcnow())
            )
            expired = result.scalars().all()
            for ga in expired:
                await self._end_giveaway(ga, session)
            await session.commit()

    @check_giveaways.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    async def _end_giveaway(self, ga: Giveaway, session):
        entries_result = await session.execute(select(GiveawayEntry).where(GiveawayEntry.giveaway_id == ga.id))
        entries = entries_result.scalars().all()

        winners_count = min(ga.winners_count, len(entries))
        winners = random.sample([e.user_id for e in entries], winners_count) if entries else []

        ga.ended = True
        ga.winners = winners

        guild = self.bot.get_guild(ga.guild_id)
        if not guild:
            return
        channel = guild.get_channel(ga.channel_id)
        if not channel:
            return

        if winners:
            winners_mentions = " ".join(f"<@{w}>" for w in winners)
            embed = discord.Embed(
                title="Giveaway beendet!",
                description=f"**Preis:** {ga.prize}\n**Gewinner:** {winners_mentions}",
                color=discord.Color.gold(),
            )
            try:
                msg = await channel.fetch_message(ga.message_id)
                await msg.edit(embed=embed, view=None)
                await channel.send(f"Herzlichen Gluckwunsch {winners_mentions}! Ihr habt **{ga.prize}** gewonnen!")
            except Exception:
                pass
        else:
            embed = discord.Embed(
                title="Giveaway beendet",
                description=f"**Preis:** {ga.prize}\nKeine Teilnehmer.",
                color=discord.Color.greyple(),
            )
            try:
                msg = await channel.fetch_message(ga.message_id)
                await msg.edit(embed=embed, view=None)
            except Exception:
                pass

    def _build_embed(self, ga: Giveaway) -> discord.Embed:
        embed = discord.Embed(
            title=ga.prize,
            description=f"Klicke auf den Button zum Teilnehmen!\n\n**Endet:** <t:{int(ga.ends_at.timestamp())}:R>\n**Gewinner:** {ga.winners_count}",
            color=discord.Color(0x5865F2),
        )
        embed.set_footer(text=f"Giveaway-ID: {ga.id}")
        return embed

    @app_commands.command(name="gstart", description="Startet ein Giveaway")
    @app_commands.default_permissions(manage_guild=True)
    async def gstart(self, interaction: discord.Interaction, prize: str, duration: str, winners: int = 1, channel: discord.TextChannel = None):
        ch = channel or interaction.channel
        secs = parse_duration(duration)
        if secs <= 0:
            await interaction.response.send_message("Ungultige Zeitangabe.", ephemeral=True)
            return

        ends_at = datetime.utcnow() + timedelta(seconds=secs)
        embed = discord.Embed(
            title=prize,
            description=f"Klicke auf den Button zum Teilnehmen!\n\n**Endet:** <t:{int(ends_at.timestamp())}:R>\n**Gewinner:** {winners}",
            color=discord.Color(0x5865F2),
        )

        msg = await ch.send(embed=embed, view=GiveawayEntryView())

        async with AsyncSessionLocal() as session:
            ga = Giveaway(
                guild_id=interaction.guild.id,
                channel_id=ch.id,
                message_id=msg.id,
                host_id=interaction.user.id,
                prize=prize,
                winners_count=winners,
                ends_at=ends_at,
            )
            session.add(ga)
            await session.commit()

        await interaction.response.send_message(f"Giveaway gestartet in {ch.mention}!", ephemeral=True)

    @app_commands.command(name="gend", description="Beendet ein Giveaway sofort")
    @app_commands.default_permissions(manage_guild=True)
    async def gend(self, interaction: discord.Interaction, message_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Giveaway).where(Giveaway.message_id == int(message_id), Giveaway.ended == False))
            ga = result.scalar_one_or_none()
            if not ga:
                await interaction.response.send_message("Giveaway nicht gefunden.", ephemeral=True)
                return
            await self._end_giveaway(ga, session)
            await session.commit()
        await interaction.response.send_message("Giveaway beendet.", ephemeral=True)

    @app_commands.command(name="greroll", description="Lost neue Gewinner aus")
    @app_commands.default_permissions(manage_guild=True)
    async def greroll(self, interaction: discord.Interaction, message_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Giveaway).where(Giveaway.message_id == int(message_id)))
            ga = result.scalar_one_or_none()
            if not ga:
                await interaction.response.send_message("Giveaway nicht gefunden.", ephemeral=True)
                return
            entries_result = await session.execute(select(GiveawayEntry).where(GiveawayEntry.giveaway_id == ga.id))
            entries = entries_result.scalars().all()

        if not entries:
            await interaction.response.send_message("Keine Teilnehmer.", ephemeral=True)
            return

        winners = random.sample([e.user_id for e in entries], min(ga.winners_count, len(entries)))
        mentions = " ".join(f"<@{w}>" for w in winners)
        await interaction.response.send_message(f"Neue Gewinner: {mentions}")


async def setup(bot):
    await bot.add_cog(Giveaways(bot))
