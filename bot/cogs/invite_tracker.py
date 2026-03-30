import asyncio
import logging
import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, func, delete
from database.connection import AsyncSessionLocal
from database.models import InviteUse
from bot.utils.helpers import get_guild_settings

log = logging.getLogger(__name__)


class InviteTracker(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # {guild_id: {code: uses}}
        self._cache: dict[int, dict[str, int]] = {}

    # ── Cache-Aufbau ──────────────────────────────────────────────────────────

    async def _build_cache(self, guild: discord.Guild) -> None:
        try:
            invites = await guild.invites()
            self._cache[guild.id] = {inv.code: inv.uses for inv in invites}
        except (discord.Forbidden, discord.HTTPException):
            self._cache[guild.id] = {}

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            await self._build_cache(guild)
        log.info("InviteTracker: Cache gebaut für %d Server", len(self.bot.guilds))

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        await self._build_cache(guild)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        self._cache.pop(guild.id, None)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite) -> None:
        if invite.guild:
            cache = self._cache.setdefault(invite.guild.id, {})
            cache[invite.code] = invite.uses or 0

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite) -> None:
        if invite.guild:
            self._cache.get(invite.guild.id, {}).pop(invite.code, None)

    # ── Member Join ───────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        guild    = member.guild
        settings = await get_guild_settings(guild.id)

        if not getattr(settings, "invite_tracker_enabled", False):
            return
        if not getattr(settings, "invite_tracker_channel", None):
            return

        # Emojis & Design
        color_hex    = getattr(settings, "invite_tracker_embed_color",  None) or "#5865F2"
        emoji_join   = getattr(settings, "invite_tracker_emoji_join",   None) or "👋"
        emoji_inv    = getattr(settings, "invite_tracker_emoji_inviter",None) or "👤"
        emoji_code   = getattr(settings, "invite_tracker_emoji_code",   None) or "🔗"
        emoji_total  = getattr(settings, "invite_tracker_emoji_total",  None) or "🎟"
        title_tpl    = getattr(settings, "invite_tracker_join_title",   None) or "Neues Mitglied!"
        message_tpl  = getattr(settings, "invite_tracker_join_message", None) or "{user} wurde von {inviter} eingeladen!"
        footer_tpl   = getattr(settings, "invite_tracker_footer_text",  None) or guild.name
        thumbnail    = getattr(settings, "invite_tracker_thumbnail_url",None)
        banner       = getattr(settings, "invite_tracker_banner_url",   None)

        def _color(h: str) -> discord.Color:
            try:
                return discord.Color(int(h.lstrip("#"), 16))
            except Exception:
                return discord.Color(0x5865F2)

        # ── Invite-Erkennung ──────────────────────────────────────────────────
        inviter: discord.Member | None = None
        used_code  = "?"
        old_cache  = self._cache.get(guild.id, {})

        try:
            new_invites = await guild.invites()
        except (discord.Forbidden, discord.HTTPException):
            new_invites = []

        new_cache: dict[str, int] = {}
        for inv in new_invites:
            new_cache[inv.code] = inv.uses or 0
            # Invite mit +1 Uses = benutzte Invite
            if inv.uses and (old_cache.get(inv.code, 0) < inv.uses):
                used_code = inv.code
                inviter   = inv.inviter  # type: ignore[assignment]

        self._cache[guild.id] = new_cache

        # ── DB speichern (DELETE+INSERT für Re-Joins) ─────────────────────────
        if inviter:
            try:
                async with AsyncSessionLocal() as session:
                    await session.execute(
                        delete(InviteUse).where(
                            InviteUse.guild_id   == guild.id,
                            InviteUse.invited_id == member.id,
                        )
                    )
                    session.add(InviteUse(
                        guild_id   = guild.id,
                        inviter_id = inviter.id,
                        invited_id = member.id,
                        code       = used_code,
                    ))
                    await session.commit()
            except Exception as e:
                log.error("InviteTracker DB error: %s", e)

        # ── Embed bauen ───────────────────────────────────────────────────────
        inviter_str  = inviter.mention if inviter else "Unbekannt"
        inviter_name = str(inviter) if inviter else "Unbekannt"

        total_invites = 0
        if inviter:
            try:
                async with AsyncSessionLocal() as session:
                    total_invites = (await session.execute(
                        select(func.count()).where(
                            InviteUse.guild_id   == guild.id,
                            InviteUse.inviter_id == inviter.id,
                        )
                    )).scalar() or 0
            except Exception:
                pass

        def _r(tpl: str) -> str:
            return (tpl
                .replace("{user}", member.mention)
                .replace("{inviter}", inviter_str)
                .replace("{code}", used_code)
                .replace("{total}", str(total_invites))
                .replace("{server}", guild.name))

        embed = discord.Embed(
            title       = f"{emoji_join} {_r(title_tpl)}",
            description = _r(message_tpl),
            color       = _color(color_hex),
        )
        embed.add_field(name=f"{emoji_inv} Eingeladen von", value=inviter_str, inline=True)
        embed.add_field(name=f"{emoji_code} Code",          value=f"`{used_code}`", inline=True)
        embed.add_field(name=f"{emoji_total} Gesamt",       value=f"{total_invites} Einladungen", inline=True)

        if thumbnail:
            embed.set_thumbnail(url=thumbnail)
        else:
            embed.set_thumbnail(url=member.display_avatar.url)

        if banner:
            embed.set_image(url=banner)

        embed.set_footer(text=_r(footer_tpl))

        channel = guild.get_channel(int(str(settings.invite_tracker_channel).strip()))
        if channel:
            try:
                await channel.send(embed=embed)
            except (discord.Forbidden, discord.HTTPException) as e:
                log.warning("InviteTracker: Kann nicht in Kanal senden: %s", e)

    # ── Slash Commands ────────────────────────────────────────────────────────

    @app_commands.command(name="invites", description="Zeigt die Einladungen eines Users")
    @app_commands.describe(user="Der User dessen Einladungen angezeigt werden (leer = dich selbst)")
    async def invites(self, interaction: discord.Interaction, user: discord.Member | None = None):
        await interaction.response.defer()
        target = user or interaction.user
        settings = await get_guild_settings(interaction.guild_id)

        emoji_lb = getattr(settings, "invite_tracker_emoji_leaderboard", None) or "🏆"
        emoji_total = getattr(settings, "invite_tracker_emoji_total", None) or "🎟"
        color_hex = getattr(settings, "invite_tracker_embed_color", None) or "#5865F2"

        def _color(h: str) -> discord.Color:
            try:
                return discord.Color(int(h.lstrip("#"), 16))
            except Exception:
                return discord.Color(0x5865F2)

        try:
            async with AsyncSessionLocal() as session:
                count = (await session.execute(
                    select(func.count()).where(
                        InviteUse.guild_id   == interaction.guild_id,
                        InviteUse.inviter_id == target.id,
                    )
                )).scalar() or 0
        except Exception:
            count = 0

        embed = discord.Embed(
            title = f"{emoji_lb} Invite-Stats",
            color = _color(color_hex),
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.add_field(name=f"{emoji_total} Einladungen", value=str(count), inline=True)
        embed.set_footer(text=interaction.guild.name)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="inviteleaderboard", description="Zeigt die Top 10 Einlader des Servers")
    async def inviteleaderboard(self, interaction: discord.Interaction):
        await interaction.response.defer()
        settings = await get_guild_settings(interaction.guild_id)

        emoji_lb   = getattr(settings, "invite_tracker_emoji_leaderboard", None) or "🏆"
        emoji_top1 = getattr(settings, "invite_tracker_emoji_top1", None) or "🥇"
        emoji_top2 = getattr(settings, "invite_tracker_emoji_top2", None) or "🥈"
        emoji_top3 = getattr(settings, "invite_tracker_emoji_top3", None) or "🥉"
        color_hex  = getattr(settings, "invite_tracker_embed_color", None) or "#5865F2"

        def _color(h: str) -> discord.Color:
            try:
                return discord.Color(int(h.lstrip("#"), 16))
            except Exception:
                return discord.Color(0x5865F2)

        medals = [emoji_top1, emoji_top2, emoji_top3]

        try:
            async with AsyncSessionLocal() as session:
                rows = (await session.execute(
                    select(InviteUse.inviter_id, func.count().label("cnt"))
                    .where(InviteUse.guild_id == interaction.guild_id)
                    .group_by(InviteUse.inviter_id)
                    .order_by(func.count().desc())
                    .limit(10)
                )).all()
        except Exception:
            rows = []

        embed = discord.Embed(
            title = f"{emoji_lb} Invite Leaderboard",
            color = _color(color_hex),
        )
        embed.set_footer(text=interaction.guild.name)

        if not rows:
            embed.description = "Noch keine Invite-Daten vorhanden."
        else:
            lines = []
            for i, (inviter_id, cnt) in enumerate(rows):
                medal = medals[i] if i < len(medals) else f"**#{i + 1}**"
                member = interaction.guild.get_member(inviter_id)
                name   = member.mention if member else f"<@{inviter_id}>"
                lines.append(f"{medal} {name} — **{cnt}** Einladungen")
            embed.description = "\n".join(lines)

        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(InviteTracker(bot))
