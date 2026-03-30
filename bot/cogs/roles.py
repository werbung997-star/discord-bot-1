import asyncio
import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import update, select, delete
from database.connection import AsyncSessionLocal
from database.models import GuildSettings, ReactionRole
from bot.utils.helpers import get_guild_settings
import logging

log = logging.getLogger(__name__)


def _parse_color(hex_color: str | None, default: int = 0x5865F2) -> int:
    if not hex_color:
        return default
    try:
        return int(hex_color.lstrip("#"), 16)
    except ValueError:
        return default


# ── Persistent Button View für Reaction Roles ─────────────────────────────────

class _RoleButton(discord.ui.Button):
    def __init__(self, role_id: int, label: str, emoji: str | None,
                 style: discord.ButtonStyle, custom_id: str):
        super().__init__(label=label, emoji=emoji, style=style, custom_id=custom_id)
        self._role_id = role_id

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        role = interaction.guild.get_role(self._role_id)
        if not role:
            await interaction.followup.send("❌ Rolle nicht gefunden.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role, reason="Reaction Role Button")
            await interaction.followup.send(f"✅ Rolle **{role.name}** entfernt.", ephemeral=True)
        else:
            await interaction.user.add_roles(role, reason="Reaction Role Button")
            await interaction.followup.send(f"✅ Rolle **{role.name}** gegeben.", ephemeral=True)


class _RRPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)


def _build_verify_embed(settings: GuildSettings, guild: discord.Guild) -> discord.Embed:
    title_emoji = settings.verify_title_emoji or "✅"
    stats_emoji = settings.verify_stats_emoji or "📊"
    count       = settings.verify_count or 0
    color       = _parse_color(settings.verify_embed_color)

    title = settings.verify_embed_title or "Verifizierung"
    title = title.replace("{server}", guild.name)

    embed = discord.Embed(
        title=f"{title_emoji} {title}",
        color=discord.Color(color),
    )

    if settings.verify_embed_desc:
        embed.description = settings.verify_embed_desc.replace("{server}", guild.name)

    if settings.verify_embed_content:
        embed.add_field(name="\u200b", value=settings.verify_embed_content, inline=False)

    embed.add_field(
        name=f"{stats_emoji} Statistik",
        value=f"{count} Nutzer bereits verifiziert.",
        inline=False,
    )

    if settings.verify_footer_text:
        embed.set_footer(text=settings.verify_footer_text.replace("{server}", guild.name))

    if settings.verify_thumbnail_url and settings.verify_thumbnail_url.startswith("http"):
        embed.set_thumbnail(url=settings.verify_thumbnail_url)

    if settings.verify_banner_url and settings.verify_banner_url.startswith("http"):
        embed.set_image(url=settings.verify_banner_url)

    return embed


def _build_view(settings: GuildSettings) -> discord.ui.View:
    button_emoji = settings.verify_button_emoji or "✅"
    counter_emoji = settings.verify_counter_emoji or "👥"
    count = settings.verify_count or 0

    view = discord.ui.View(timeout=None)

    verify_btn = discord.ui.Button(
        label="Verifizieren",
        style=discord.ButtonStyle.success,
        emoji=button_emoji,
        custom_id="verify_button",
    )
    view.add_item(verify_btn)

    counter_btn = discord.ui.Button(
        label=f"Verifiziert: {count}",
        style=discord.ButtonStyle.secondary,
        emoji=counter_emoji,
        custom_id="verify_counter",
        disabled=True,
    )
    view.add_item(counter_btn)

    return view


class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verifizieren",
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id="verify_button",
    )
    async def verify_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        log.info("verify_button geklickt von %s (Guild: %s)", interaction.user, interaction.guild_id)
        # Interaction SOFORT bestätigen – innerhalb 3 Sekunden, sonst "fehlgeschlagen"
        try:
            await interaction.response.defer(ephemeral=True)
        except (discord.InteractionResponded, discord.NotFound):
            pass
        except Exception:
            try:
                await interaction.response.send_message("❌ Interner Fehler beim Starten.", ephemeral=True)
            except Exception:
                pass
            return

        try:
            guild    = interaction.guild
            settings = await get_guild_settings(guild.id)

            if not settings or not settings.verify_enabled:
                await interaction.followup.send("Verify ist deaktiviert.", ephemeral=True)
                return

            role_id = settings.verify_role
            if not role_id:
                await interaction.followup.send("Keine Verify-Rolle konfiguriert.", ephemeral=True)
                return

            role = guild.get_role(int(str(role_id).strip()))
            if not role:
                await interaction.followup.send("Verify-Rolle nicht gefunden. Bitte Rollen-ID im Dashboard prüfen.", ephemeral=True)
                return

            if role in interaction.user.roles:
                await interaction.followup.send("Du bist bereits verifiziert! ✅", ephemeral=True)
                return

            await interaction.user.add_roles(role, reason="Verify-Button")

            async with AsyncSessionLocal() as session:
                await session.execute(
                    update(GuildSettings)
                    .where(GuildSettings.id == guild.id)
                    .values(verify_count=(settings.verify_count or 0) + 1)
                )
                await session.commit()

            await interaction.followup.send("✅ Du wurdest erfolgreich verifiziert!", ephemeral=True)

            # Embed-Counter aktualisieren
            try:
                updated = await get_guild_settings(guild.id)
                if settings.verify_message_id and settings.verify_channel:
                    channel = guild.get_channel(int(str(settings.verify_channel).strip()))
                    if channel:
                        msg       = await channel.fetch_message(int(str(settings.verify_message_id).strip()))
                        new_embed = _build_verify_embed(updated, guild)
                        new_view  = _build_view(updated)
                        await msg.edit(embed=new_embed, view=new_view)
            except Exception:
                pass

        except Exception as e:
            log.error("verify_button Fehler: %s", e, exc_info=True)
            try:
                await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)
            except Exception:
                pass

    @discord.ui.button(
        label="Verifiziert: 0",
        style=discord.ButtonStyle.secondary,
        emoji="👥",
        custom_id="verify_counter",
        disabled=True,
    )
    async def counter_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        pass


class Roles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.add_view(VerifyView())

    @app_commands.command(name="verify-setup", description="Sendet das Verify-Panel in den konfigurierten Kanal")
    @app_commands.default_permissions(administrator=True)
    async def verify_setup(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            settings = await get_guild_settings(interaction.guild_id)

            if not settings or not settings.verify_enabled:
                await interaction.followup.send("Verify ist im Dashboard nicht aktiviert.", ephemeral=True)
                return

            if not settings.verify_channel:
                await interaction.followup.send("Kein Verify-Kanal im Dashboard konfiguriert.", ephemeral=True)
                return

            channel = interaction.guild.get_channel(int(str(settings.verify_channel).strip()))
            if not channel:
                await interaction.followup.send("Verify-Kanal nicht gefunden. Bitte Kanal-ID im Dashboard prüfen.", ephemeral=True)
                return

            embed = _build_verify_embed(settings, interaction.guild)
            view  = _build_view(settings)
            msg   = await channel.send(embed=embed, view=view)

            async with AsyncSessionLocal() as session:
                await session.execute(
                    update(GuildSettings)
                    .where(GuildSettings.id == interaction.guild_id)
                    .values(verify_message_id=msg.id)
                )
                await session.commit()

            await interaction.followup.send(
                f"✅ Verify-Panel wurde in {channel.mention} gesendet!", ephemeral=True
            )
        except Exception as e:
            log.error("verify_setup Fehler: %s", e, exc_info=True)
            await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)

    @app_commands.command(name="verify-reset", description="Setzt den Verify-Zähler zurück")
    @app_commands.default_permissions(administrator=True)
    async def verify_reset(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(
                    update(GuildSettings)
                    .where(GuildSettings.id == interaction.guild_id)
                    .values(verify_count=0)
                )
                await session.commit()
            await interaction.followup.send("✅ Verify-Zähler zurückgesetzt.", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)

    @app_commands.command(name="roleall", description="Gibt allen Servermitgliedern eine Rolle")
    @app_commands.describe(rolle="Die Rolle, die alle Mitglieder erhalten sollen")
    async def roleall(self, interaction: discord.Interaction, rolle: discord.Role):
        await interaction.response.defer()

        guild    = interaction.guild
        settings = await get_guild_settings(guild.id)

        # ── Berechtigungsprüfung ──────────────────────────────────────────────
        allowed_roles = getattr(settings, "roleall_allowed_roles", None) or []
        user_role_ids = [r.id for r in interaction.user.roles]
        has_perm = interaction.user.guild_permissions.manage_roles
        if not has_perm and allowed_roles:
            has_perm = any(str(r) in [str(x) for x in allowed_roles] for r in user_role_ids)
        if not has_perm:
            await interaction.followup.send("❌ Du hast keine Berechtigung für diesen Command.", ephemeral=True)
            return

        # ── Farbe + Emojis ────────────────────────────────────────────────────
        color_hex      = getattr(settings, "roleall_embed_color", None) or "#5865F2"
        emoji_title    = getattr(settings, "roleall_emoji_title", None) or "👑"
        emoji_progress = getattr(settings, "roleall_emoji_progress", None) or "🟢"
        emoji_done     = getattr(settings, "roleall_emoji_done", None) or "✅"

        def _color(h: str) -> discord.Color:
            try:
                return discord.Color(int(h.lstrip("#"), 16))
            except Exception:
                return discord.Color(0x5865F2)

        def _bar(done: int, total: int, width: int = 10) -> str:
            filled = int(width * done / total) if total else 0
            return "█" * filled + "░" * (width - filled)

        members      = [m for m in guild.members if not m.bot]
        total        = len(members)
        est_secs     = max(1, total // 2)
        est_str      = f"~{est_secs // 60} Min." if est_secs >= 60 else f"~{est_secs} Sek."

        # ── Start-Embed ───────────────────────────────────────────────────────
        start_embed = discord.Embed(
            title=f"{emoji_title} Das Rollen verteilen startet",
            color=_color(color_hex),
        )
        start_embed.add_field(name="Rolle", value=rolle.mention, inline=True)
        start_embed.add_field(name="Mitglieder", value=f"**{total}**", inline=True)
        start_embed.add_field(name="Dauer", value=f"Der Bot sollte dafür **{est_str}** brauchen.", inline=False)
        start_embed.set_footer(text=f"{interaction.user} • {guild.name}")
        msg = await interaction.followup.send(embed=start_embed)

        # ── Loop ──────────────────────────────────────────────────────────────
        success = 0
        failed  = 0

        for i, member in enumerate(members):
            try:
                if rolle not in member.roles:
                    await member.add_roles(rolle, reason=f"Roleall von {interaction.user}")
                success += 1
            except (discord.Forbidden, discord.HTTPException):
                failed += 1

            # Rate-Limit-Pause alle 10 Member
            if (i + 1) % 10 == 0:
                await asyncio.sleep(0.5)

            # Progress-Update alle 15 Member
            if (i + 1) % 15 == 0:
                pct    = int((i + 1) / total * 100)
                bar    = _bar(i + 1, total)
                rem    = total - (i + 1)
                r_secs = max(1, rem // 2)
                r_str  = f"~{r_secs // 60} Min." if r_secs >= 60 else f"~{r_secs} Sek."
                prog_embed = discord.Embed(
                    title=f"Es werden an **{total} Member** die Rolle verteilt.",
                    color=_color(color_hex),
                )
                prog_embed.add_field(name="Rolle", value=rolle.mention, inline=False)
                prog_embed.add_field(
                    name="\u200b",
                    value=f"{emoji_progress} `[{bar}]` {pct}%\nFortschritt: **{i+1}/{total}**\nDer Bot sollte dafür **{r_str}** brauchen.",
                    inline=False,
                )
                prog_embed.set_footer(text="(Bearbeitet)")
                try:
                    await msg.edit(embed=prog_embed)
                except Exception:
                    pass

        # ── Fertig-Embed ──────────────────────────────────────────────────────
        done_embed = discord.Embed(
            title=f"{emoji_done} Roleall abgeschlossen",
            color=discord.Color.green(),
        )
        done_embed.add_field(
            name="Rolle",
            value=f"{rolle.mention} — Erfolgreich: **{success}/{total}**",
            inline=False,
        )
        if failed:
            done_embed.add_field(name="❌ Fehlgeschlagen", value=str(failed), inline=True)
        done_embed.set_footer(text="(Bearbeitet)")
        try:
            await msg.edit(embed=done_embed)
        except Exception:
            pass

        # ── Log-Kanal ─────────────────────────────────────────────────────────
        log_channel_id = getattr(settings, "roleall_log_channel", None)
        if log_channel_id:
            log_ch = guild.get_channel(int(str(log_channel_id).strip()))
            if log_ch:
                log_embed = discord.Embed(
                    title=f"{emoji_title} Roleall Log",
                    color=_color(color_hex),
                )
                log_embed.add_field(name="👤 Moderator", value=interaction.user.mention, inline=False)
                log_embed.add_field(name="🎭 Rolle",      value=rolle.mention,           inline=True)
                log_embed.add_field(name="✅ Erfolgreich", value=str(success),            inline=True)
                log_embed.add_field(name="❌ Fehlgeschlagen", value=str(failed),          inline=True)
                log_embed.set_footer(text=f"Guild ID: {guild.id}")
                try:
                    await log_ch.send(embed=log_embed)
                except Exception:
                    pass


    @app_commands.command(name="giveroleall", description="Gibt allen Servermitgliedern eine Rolle")
    @app_commands.describe(rolle="Die Rolle, die alle Mitglieder erhalten sollen")
    async def giveroleall(self, interaction: discord.Interaction, rolle: discord.Role):
        await self.roleall.callback(self, interaction, rolle)

    # ── Reaction Roles ────────────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(_RRPanelView())

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        """Fängt Reaction-Role Button-Klicks ab (custom_id = rr_role_{role_id})."""
        if interaction.type != discord.InteractionType.component:
            return
        custom_id = (interaction.data or {}).get("custom_id", "")
        if not custom_id.startswith("rr_role_"):
            return
        try:
            role_id = int(custom_id.split("rr_role_", 1)[1])
        except (ValueError, IndexError):
            await interaction.response.send_message("❌ Ungültige Rollen-ID.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.followup.send("❌ Rolle nicht gefunden.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.user.remove_roles(role, reason="Reaction Role Panel")
            await interaction.followup.send(f"✅ Rolle **{role.name}** entfernt.", ephemeral=True)
        else:
            await interaction.user.add_roles(role, reason="Reaction Role Panel")
            await interaction.followup.send(f"✅ Rolle **{role.name}** gegeben.", ephemeral=True)

    @app_commands.command(name="rr-panel", description="Sendet oder aktualisiert das Reaction-Roles Panel")
    @app_commands.default_permissions(manage_roles=True)
    async def rr_panel(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild    = interaction.guild
        settings = await get_guild_settings(guild.id)

        if not getattr(settings, "rr_channel", None):
            await interaction.followup.send("❌ Kein Panel-Kanal konfiguriert. Bitte im Dashboard einstellen.", ephemeral=True)
            return

        channel = guild.get_channel(int(str(settings.rr_channel).strip()))
        if not channel:
            await interaction.followup.send("❌ Kanal nicht gefunden.", ephemeral=True)
            return

        # Rollen-Einträge laden
        async with AsyncSessionLocal() as session:
            rows = (await session.execute(
                select(ReactionRole)
                .where(ReactionRole.guild_id == guild.id)
                .order_by(ReactionRole.sort_order)
            )).scalars().all()

        color_int = _parse_color(getattr(settings, "rr_embed_color", None))
        embed = discord.Embed(
            title       = getattr(settings, "rr_embed_title", None) or "🎭 Rollen-Auswahl",
            description = getattr(settings, "rr_embed_desc",  None) or "Klicke auf einen Button um dir eine Rolle zu geben oder zu entfernen.",
            color       = discord.Color(color_int),
        )
        thumbnail = getattr(settings, "rr_thumbnail_url", None)
        banner    = getattr(settings, "rr_banner_url", None)
        footer    = getattr(settings, "rr_footer", None)
        if thumbnail:
            embed.set_thumbnail(url=thumbnail)
        if banner:
            embed.set_image(url=banner)
        if footer:
            embed.set_footer(text=footer)

        use_buttons = getattr(settings, "rr_use_buttons", True)

        if use_buttons:
            view = _RRPanelView()
            _style_map = {
                "primary":   discord.ButtonStyle.primary,
                "secondary": discord.ButtonStyle.secondary,
                "success":   discord.ButtonStyle.success,
                "danger":    discord.ButtonStyle.danger,
            }
            for row in rows:
                style = _style_map.get(row.button_style or "primary", discord.ButtonStyle.primary)
                label = row.button_text or "Rolle"
                emoji = row.emoji or None
                view.add_item(_RoleButton(
                    role_id    = row.role_id,
                    label      = label,
                    emoji      = emoji,
                    style      = style,
                    custom_id  = f"rr_role_{row.role_id}",
                ))
        else:
            view = discord.utils.MISSING

        # Bestehendes Panel editieren oder neu senden
        panel_msg_id = getattr(settings, "rr_panel_message_id", None)
        msg          = None
        if panel_msg_id:
            try:
                msg = await channel.fetch_message(int(str(panel_msg_id).strip()))
                await msg.edit(embed=embed, view=view if use_buttons else discord.utils.MISSING)
            except (discord.NotFound, discord.HTTPException):
                msg = None

        if not msg:
            msg = await channel.send(embed=embed, view=view if use_buttons else discord.utils.MISSING)
            # Reaktionen hinzufügen wenn nicht Button-Modus
            if not use_buttons:
                for row in rows:
                    if row.emoji:
                        try:
                            await msg.add_reaction(row.emoji)
                        except Exception:
                            pass

        # Message-ID speichern
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(GuildSettings)
                .where(GuildSettings.id == guild.id)
                .values(rr_panel_message_id=msg.id)
            )
            await session.commit()

        await interaction.followup.send("✅ Panel gesendet/aktualisiert!", ephemeral=True)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.user_id == self.bot.user.id:
            return
        await self._handle_reaction(payload, add=True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        await self._handle_reaction(payload, add=False)

    async def _handle_reaction(self, payload: discord.RawReactionActionEvent, add: bool):
        settings = await get_guild_settings(payload.guild_id)
        if getattr(settings, "rr_use_buttons", True):
            return
        panel_msg_id = getattr(settings, "rr_panel_message_id", None)
        if not panel_msg_id or payload.message_id != int(str(panel_msg_id).strip()):
            return

        emoji_str = str(payload.emoji)
        async with AsyncSessionLocal() as session:
            row = (await session.execute(
                select(ReactionRole).where(
                    ReactionRole.guild_id == payload.guild_id,
                    ReactionRole.emoji    == emoji_str,
                )
            )).scalar_one_or_none()

        if not row:
            return

        guild  = self.bot.get_guild(payload.guild_id)
        member = guild.get_member(payload.user_id) if guild else None
        if not member or not guild:
            return

        role = guild.get_role(row.role_id)
        if not role:
            return

        try:
            if add:
                await member.add_roles(role, reason="Reaction Role")
            else:
                await member.remove_roles(role, reason="Reaction Role")
        except discord.Forbidden:
            pass


async def setup(bot):
    await bot.add_cog(Roles(bot))
