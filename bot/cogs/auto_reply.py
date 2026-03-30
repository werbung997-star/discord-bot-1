import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, delete
from database.connection import AsyncSessionLocal
from database.models import AutoReply, StickyMessage
import asyncio


class AutoReplyAndSticky(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._sticky_lock: set[int] = set()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        guild_id = message.guild.id

        await self._handle_auto_reply(message)
        await self._handle_sticky(message)

    async def _handle_auto_reply(self, message: discord.Message):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(AutoReply).where(AutoReply.guild_id == message.guild.id, AutoReply.enabled == True)
            )
            triggers = result.scalars().all()

        text = message.content.lower()
        for t in triggers:
            trigger = t.trigger.lower()
            match = False
            if t.match_type == "exact":
                match = text == trigger
            elif t.match_type == "startswith":
                match = text.startswith(trigger)
            else:
                match = trigger in text

            if match:
                await message.channel.send(t.response)
                break

    async def _handle_sticky(self, message: discord.Message):
        channel_id = message.channel.id
        if channel_id in self._sticky_lock:
            return

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(StickyMessage).where(StickyMessage.channel_id == channel_id, StickyMessage.enabled == True)
            )
            sticky = result.scalar_one_or_none()

        if not sticky:
            return

        self._sticky_lock.add(channel_id)
        await asyncio.sleep(1)

        try:
            if sticky.last_message_id:
                try:
                    old = await message.channel.fetch_message(sticky.last_message_id)
                    await old.delete()
                except Exception:
                    pass

            new_msg = await message.channel.send(
                embed=discord.Embed(description=sticky.content, color=discord.Color(0x5865F2))
            )

            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(StickyMessage).where(StickyMessage.channel_id == channel_id)
                )
                s = result.scalar_one_or_none()
                if s:
                    s.last_message_id = new_msg.id
                    await session.commit()
        finally:
            self._sticky_lock.discard(channel_id)

    # ── Slash Commands ────────────────────────────────────────────────────────
    autoreply_group = app_commands.Group(name="autoreply", description="Auto-Reply verwalten")

    @autoreply_group.command(name="add", description="Neuen Trigger hinzufugen")
    @app_commands.default_permissions(manage_guild=True)
    async def autoreply_add(self, interaction: discord.Interaction, trigger: str, response: str, match_type: str = "contains"):
        async with AsyncSessionLocal() as session:
            session.add(AutoReply(guild_id=interaction.guild.id, trigger=trigger, response=response, match_type=match_type))
            await session.commit()
        await interaction.response.send_message(f"Trigger `{trigger}` hinzugefugt.", ephemeral=True)

    @autoreply_group.command(name="list", description="Alle Trigger anzeigen")
    @app_commands.default_permissions(manage_guild=True)
    async def autoreply_list(self, interaction: discord.Interaction):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(AutoReply).where(AutoReply.guild_id == interaction.guild.id))
            items = result.scalars().all()
        if not items:
            await interaction.response.send_message("Keine Trigger vorhanden.", ephemeral=True)
            return
        embed = discord.Embed(title="Auto-Reply Trigger", color=discord.Color(0x5865F2))
        for item in items:
            embed.add_field(name=f"#{item.id} [{item.match_type}]", value=f"**Trigger:** `{item.trigger}`\n**Antwort:** {item.response}", inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @autoreply_group.command(name="remove", description="Trigger loschen")
    @app_commands.default_permissions(manage_guild=True)
    async def autoreply_remove(self, interaction: discord.Interaction, trigger_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(AutoReply).where(AutoReply.id == trigger_id, AutoReply.guild_id == interaction.guild.id))
            await session.commit()
        await interaction.response.send_message(f"Trigger `#{trigger_id}` geloscht.", ephemeral=True)

    sticky_group = app_commands.Group(name="sticky", description="Sticky Message verwalten")

    @sticky_group.command(name="set", description="Sticky Message setzen")
    @app_commands.default_permissions(manage_messages=True)
    async def sticky_set(self, interaction: discord.Interaction, channel: discord.TextChannel, content: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(StickyMessage).where(StickyMessage.channel_id == channel.id))
            existing = result.scalar_one_or_none()
            if existing:
                existing.content = content
                existing.enabled = True
            else:
                session.add(StickyMessage(guild_id=interaction.guild.id, channel_id=channel.id, content=content))
            await session.commit()
        await interaction.response.send_message(f"Sticky Message in {channel.mention} gesetzt.", ephemeral=True)

    @sticky_group.command(name="remove", description="Sticky Message entfernen")
    @app_commands.default_permissions(manage_messages=True)
    async def sticky_remove(self, interaction: discord.Interaction, channel: discord.TextChannel):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(StickyMessage).where(StickyMessage.channel_id == channel.id))
            await session.commit()
        await interaction.response.send_message(f"Sticky Message in {channel.mention} entfernt.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(AutoReplyAndSticky(bot))
