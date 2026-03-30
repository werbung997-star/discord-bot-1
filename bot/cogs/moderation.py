import discord
from discord.ext import commands, tasks
from discord import app_commands
from sqlalchemy import select, delete
from database.connection import AsyncSessionLocal
from database.models import Warning, TimedAction, GuildSettings
from bot.utils.helpers import get_guild_settings, parse_duration, format_duration, mod_embed
from datetime import datetime, timedelta


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_timed_actions.start()

    def cog_unload(self):
        self.check_timed_actions.cancel()

    @tasks.loop(minutes=1)
    async def check_timed_actions(self):
        async with AsyncSessionLocal() as session:
            now = datetime.utcnow()
            result = await session.execute(
                select(TimedAction).where(TimedAction.expires_at <= now)
            )
            actions = result.scalars().all()
            for action in actions:
                guild = self.bot.get_guild(action.guild_id)
                if not guild:
                    continue
                try:
                    if action.action_type == "ban":
                        user = discord.Object(id=action.user_id)
                        await guild.unban(user, reason="TempBan abgelaufen")
                    elif action.action_type == "mute":
                        settings = await get_guild_settings(guild.id)
                        member = guild.get_member(action.user_id)
                        if member and settings.mute_role:
                            role = guild.get_role(settings.mute_role)
                            if role:
                                await member.remove_roles(role, reason="TempMute abgelaufen")
                except Exception:
                    pass
                await session.delete(action)
            await session.commit()

    @check_timed_actions.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    async def _send_mod_log(self, guild, embed, channel_id=None):
        if channel_id:
            ch = guild.get_channel(channel_id)
            if ch:
                await ch.send(embed=embed)
                return
        settings = await get_guild_settings(guild.id)
        if settings.mod_log_channel:
            ch = guild.get_channel(settings.mod_log_channel)
            if ch:
                await ch.send(embed=embed)

    # ── Ban ───────────────────────────────────────────────────────────────────
    @app_commands.command(name="ban", description="Bannt einen Nutzer")
    @app_commands.default_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Kein Grund angegeben"):
        await member.ban(reason=reason)
        embed = mod_embed("Nutzer gebannt", f"{member.mention} wurde von {interaction.user.mention} gebannt.\n**Grund:** {reason}", discord.Color.red())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    @app_commands.command(name="unban", description="Entbannt einen Nutzer per ID")
    @app_commands.default_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str, reason: str = "Kein Grund angegeben"):
        user = discord.Object(id=int(user_id))
        await interaction.guild.unban(user, reason=reason)
        embed = mod_embed("Nutzer entbannt", f"Nutzer `{user_id}` wurde entbannt.", discord.Color.green())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    @app_commands.command(name="tempban", description="Bannt temporar (z.B. 1d, 12h)")
    @app_commands.default_permissions(ban_members=True)
    async def tempban(self, interaction: discord.Interaction, member: discord.Member, duration: str, reason: str = "Kein Grund angegeben"):
        secs = parse_duration(duration)
        if secs <= 0:
            await interaction.response.send_message("Ungultige Zeitangabe.", ephemeral=True)
            return
        expires = datetime.utcnow() + timedelta(seconds=secs)
        await member.ban(reason=f"TempBan: {reason}")
        async with AsyncSessionLocal() as session:
            session.add(TimedAction(guild_id=interaction.guild.id, user_id=member.id, action_type="ban", expires_at=expires))
            await session.commit()
        embed = mod_embed("Nutzer temp-gebannt", f"{member.mention} fur `{duration}` gebannt.\n**Grund:** {reason}", discord.Color.orange())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    # ── Mute / Unmute ─────────────────────────────────────────────────────────
    @app_commands.command(name="mute", description="Mutet einen Nutzer")
    @app_commands.default_permissions(manage_roles=True)
    async def mute(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Kein Grund angegeben"):
        settings = await get_guild_settings(interaction.guild.id)
        if not settings.mute_role:
            await interaction.response.send_message("Kein Mute-Rolle konfiguriert.", ephemeral=True)
            return
        role = interaction.guild.get_role(settings.mute_role)
        await member.add_roles(role, reason=reason)
        embed = mod_embed("Nutzer gemutet", f"{member.mention} wurde gemutet.\n**Grund:** {reason}", discord.Color.greyple())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    @app_commands.command(name="unmute", description="Entmutet einen Nutzer")
    @app_commands.default_permissions(manage_roles=True)
    async def unmute(self, interaction: discord.Interaction, member: discord.Member):
        settings = await get_guild_settings(interaction.guild.id)
        if not settings.mute_role:
            await interaction.response.send_message("Kein Mute-Rolle konfiguriert.", ephemeral=True)
            return
        role = interaction.guild.get_role(settings.mute_role)
        await member.remove_roles(role)
        embed = mod_embed("Nutzer entmutet", f"{member.mention} wurde entmutet.", discord.Color.green())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    @app_commands.command(name="tempmute", description="Mutet temporar")
    @app_commands.default_permissions(manage_roles=True)
    async def tempmute(self, interaction: discord.Interaction, member: discord.Member, duration: str, reason: str = "Kein Grund"):
        settings = await get_guild_settings(interaction.guild.id)
        if not settings.mute_role:
            await interaction.response.send_message("Kein Mute-Rolle konfiguriert.", ephemeral=True)
            return
        secs = parse_duration(duration)
        if secs <= 0:
            await interaction.response.send_message("Ungultige Zeitangabe.", ephemeral=True)
            return
        role = interaction.guild.get_role(settings.mute_role)
        expires = datetime.utcnow() + timedelta(seconds=secs)
        await member.add_roles(role, reason=f"TempMute: {reason}")
        async with AsyncSessionLocal() as session:
            session.add(TimedAction(guild_id=interaction.guild.id, user_id=member.id, action_type="mute", expires_at=expires))
            await session.commit()
        embed = mod_embed("Nutzer temp-gemutet", f"{member.mention} fur `{duration}` gemutet.", discord.Color.greyple())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    # ── Kick ──────────────────────────────────────────────────────────────────
    @app_commands.command(name="kick", description="Kickt einen Nutzer")
    @app_commands.default_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Kein Grund angegeben"):
        try:
            await member.send(embed=mod_embed("Du wurdest gekickt", f"Du wurdest von **{interaction.guild.name}** gekickt.\n**Grund:** {reason}", discord.Color.red()))
        except Exception:
            pass
        await member.kick(reason=reason)
        embed = mod_embed("Nutzer gekickt", f"{member.mention} wurde gekickt.\n**Grund:** {reason}", discord.Color.red())
        await interaction.response.send_message(embed=embed)
        await self._send_mod_log(interaction.guild, embed)

    # ── Warn ──────────────────────────────────────────────────────────────────
    @app_commands.command(name="warn", description="Verwarnt einen Nutzer")
    @app_commands.default_permissions(moderate_members=True)
    async def warn(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Kein Grund"):
        settings = await get_guild_settings(interaction.guild.id)
        auth_roles = [int(r) for r in (settings.warn_authorized_roles or []) if str(r).isdigit()]
        if auth_roles:
            user_role_ids = [role.id for role in interaction.user.roles]
            if not any(rid in user_role_ids for rid in auth_roles) and not interaction.user.guild_permissions.administrator:
                await interaction.response.send_message(settings.warn_no_permission or "You don't have permission...", ephemeral=True)
                return

        async with AsyncSessionLocal() as session:
            session.add(Warning(guild_id=interaction.guild.id, user_id=member.id, moderator_id=interaction.user.id, reason=reason))
            await session.commit()

        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Warning).where(Warning.guild_id == interaction.guild.id, Warning.user_id == member.id))
            all_warns = result.scalars().all()
        count = len(all_warns)
        max_w = settings.warn_max_warnings or 3
        color_int = 0xFEE75C
        try:
            color_int = int((settings.warn_embed_color or "#FEE75C").lstrip("#"), 16)
        except Exception:
            pass

        w_emoji = settings.warn_emoji or "⚠️"
        title   = settings.warn_title or "Warning"
        f_user  = settings.warn_field_user or "User"
        f_mod   = settings.warn_field_moderator or "Moderator"
        f_rea   = settings.warn_field_reason or "Reason"
        f_war   = settings.warn_field_warnings or "Warnings"

        embed = discord.Embed(title=f"{w_emoji} {title}", color=discord.Color(color_int))
        embed.add_field(name=f_user, value=member.mention, inline=True)
        embed.add_field(name=f_mod, value=interaction.user.mention, inline=True)
        embed.add_field(name=f_rea, value=reason, inline=False)
        embed.add_field(name=f"{w_emoji} {f_war}", value=f"{count}/{max_w}", inline=True)
        await interaction.response.send_message(embed=embed)

        log_ch_id = settings.warn_log_channel or settings.mod_log_channel
        await self._send_mod_log(interaction.guild, embed, log_ch_id)

        if settings.warn_dm_on_warn:
            dm_msg = (settings.warn_dm_message or "Du wurdest von {moderator} verwarnt!\n\nGrund: {reason}\nVerwarnungen: {count}/{max}") \
                .replace("{moderator}", str(interaction.user)) \
                .replace("{reason}", reason) \
                .replace("{count}", str(count)) \
                .replace("{max}", str(max_w))
            try:
                await member.send(embed=discord.Embed(title=settings.warn_dm_title or "Warning received", description=dm_msg, color=discord.Color(color_int)))
            except Exception:
                pass

        if count >= max_w and settings.warn_auto_action and settings.warn_auto_action != "none":
            action = settings.warn_auto_action
            try:
                if action == "kick":
                    await member.kick(reason=f"Maximale Verwarnungen ({max_w}) erreicht")
                elif action == "ban":
                    await member.ban(reason=f"Maximale Verwarnungen ({max_w}) erreicht")
                elif action == "mute" and settings.mute_role:
                    role = interaction.guild.get_role(settings.mute_role)
                    if role:
                        await member.add_roles(role, reason=f"Maximale Verwarnungen ({max_w}) erreicht")
            except Exception:
                pass
            if settings.warn_dm_on_action:
                dm_act = (settings.warn_dm_action_message or "Du wurdest aus dem Server {action}!\n\nGrund: Maximale Verwarnungen ({count}/{max}) erreicht.") \
                    .replace("{action}", action) \
                    .replace("{count}", str(count)) \
                    .replace("{max}", str(max_w)) \
                    .replace("{server}", interaction.guild.name)
                try:
                    await member.send(embed=discord.Embed(description=dm_act, color=discord.Color.red()))
                except Exception:
                    pass

    @app_commands.command(name="warnings", description="Zeigt Verwarnungen eines Nutzers")
    @app_commands.default_permissions(moderate_members=True)
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        settings = await get_guild_settings(interaction.guild.id)
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Warning).where(Warning.guild_id == interaction.guild.id, Warning.user_id == member.id))
            warns = result.scalars().all()
        if not warns:
            await interaction.response.send_message(f"{member.mention} hat keine Verwarnungen.", ephemeral=True)
            return
        max_w   = settings.warn_max_warnings or 3
        l_emoji = settings.warn_list_emoji or "📋"
        r_emoji = settings.warn_reason_emoji or "📛"
        m_emoji = settings.warn_moderator_emoji or "🔵"
        sw_title = (settings.warn_showwarns_title or "Warnings — {user}").replace("{user}", str(member))
        color_int = 0xFEE75C
        try:
            color_int = int((settings.warn_embed_color or "#FEE75C").lstrip("#"), 16)
        except Exception:
            pass
        embed = discord.Embed(title=f"{l_emoji} {sw_title}", color=discord.Color(color_int))
        for i, w in enumerate(warns, 1):
            embed.add_field(
                name=f"#{i} — {w.created_at.strftime('%d.%m.%Y')}",
                value=f"{r_emoji} {w.reason}\n{m_emoji} <@{w.moderator_id}>",
                inline=False
            )
        embed.set_footer(text=f"{len(warns)}/{max_w} {settings.warn_field_warnings or 'Warnings'}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="removewarn", description="Entfernt eine Verwarnung")
    @app_commands.default_permissions(moderate_members=True)
    async def removewarn(self, interaction: discord.Interaction, member: discord.Member, warn_number: int = 1):
        settings = await get_guild_settings(interaction.guild.id)
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Warning).where(Warning.guild_id == interaction.guild.id, Warning.user_id == member.id))
            warns = result.scalars().all()
        if not warns or warn_number < 1 or warn_number > len(warns):
            await interaction.response.send_message("Verwarnung nicht gefunden.", ephemeral=True)
            return
        target = warns[warn_number - 1]
        async with AsyncSessionLocal() as session:
            await session.execute(delete(Warning).where(Warning.id == target.id))
            await session.commit()
        max_w = settings.warn_max_warnings or 3
        remaining = len(warns) - 1
        color_int = 0xFEE75C
        try:
            color_int = int((settings.warn_embed_color or "#FEE75C").lstrip("#"), 16)
        except Exception:
            pass
        embed = discord.Embed(title=f"🗑 Verwarnung entfernt", color=discord.Color(color_int))
        embed.add_field(name=settings.warn_field_user or "User", value=member.mention, inline=True)
        embed.add_field(name=settings.warn_field_removed_by or "Removed by", value=interaction.user.mention, inline=True)
        embed.add_field(name=settings.warn_field_reason_was or "Reason was", value=target.reason, inline=False)
        embed.add_field(name=f"{settings.warn_emoji or '⚠️'} {settings.warn_field_remaining or 'Remaining'}", value=f"{remaining}/{max_w}", inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="clearwarnings", description="Loscht alle Verwarnungen eines Nutzers")
    @app_commands.default_permissions(administrator=True)
    async def clearwarnings(self, interaction: discord.Interaction, member: discord.Member):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(Warning).where(Warning.guild_id == interaction.guild.id, Warning.user_id == member.id))
            await session.commit()
        await interaction.response.send_message(f"Alle Verwarnungen von {member.mention} geloscht.", ephemeral=True)

    # ── Lock / Unlock ─────────────────────────────────────────────────────────
    @app_commands.command(name="lock", description="Sperrt einen Kanal")
    @app_commands.default_permissions(manage_channels=True)
    async def lock(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        ch = channel or interaction.channel
        overwrite = ch.overwrites_for(interaction.guild.default_role)
        overwrite.send_messages = False
        await ch.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await interaction.response.send_message(f"{ch.mention} wurde gesperrt.")

    @app_commands.command(name="unlock", description="Entsperrt einen Kanal")
    @app_commands.default_permissions(manage_channels=True)
    async def unlock(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        ch = channel or interaction.channel
        overwrite = ch.overwrites_for(interaction.guild.default_role)
        overwrite.send_messages = None
        await ch.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await interaction.response.send_message(f"{ch.mention} wurde entsperrt.")


async def setup(bot):
    await bot.add_cog(Moderation(bot))
