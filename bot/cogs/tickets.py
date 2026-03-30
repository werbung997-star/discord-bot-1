import io
import asyncio
import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, update, func
from datetime import datetime

from database.connection import AsyncSessionLocal
from database.models import Ticket, GuildSettings
from bot.utils.helpers import get_guild_settings


# ── Feedback Modal ─────────────────────────────────────────────────────────────
class FeedbackModal(discord.ui.Modal, title="Feedback"):
    comment = discord.ui.TextInput(
        label="Dein Kommentar (optional)",
        placeholder="z.B. Super Support, sehr schnelle Hilfe!",
        required=False,
        max_length=500,
        style=discord.TextStyle.paragraph,
    )

    def __init__(self, stars: int, ticket_data: dict, guild_id: int, feedback_channel_id: int | None, thumb: str | None):
        super().__init__(title=f"Feedback – {stars} Stern{'en' if stars > 1 else ''}")
        self.stars = stars
        self.ticket_data = ticket_data
        self.guild_id = guild_id
        self.feedback_channel_id = feedback_channel_id
        self.thumb = thumb

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        star_str = "⭐" * self.stars
        embed = discord.Embed(
            title="📬 Ein neues Feedback ist eingegangen",
            color=discord.Color(0xFFD700),
            timestamp=datetime.utcnow(),
        )
        if self.thumb:
            embed.set_thumbnail(url=self.thumb)
        embed.add_field(name="👤 Benutzer",   value=interaction.user.mention,              inline=False)
        embed.add_field(name="⭐ Bewertung",  value=f"{star_str} ({self.stars}/5 Sterne)", inline=False)
        embed.add_field(name="💬 Aktivität",  value=f"{self.ticket_data.get('msg_count',0)} Nachrichten im Ticket", inline=False)
        embed.add_field(name="📝 Kommentar",  value=self.comment.value or "Kein Kommentar", inline=False)
        embed.set_footer(text="Vielen Dank für dein Feedback!")

        guild = interaction.client.get_guild(self.guild_id)
        if guild and self.feedback_channel_id:
            ch = guild.get_channel(self.feedback_channel_id)
            if ch:
                try:
                    await ch.send(embed=embed)
                except Exception:
                    pass
        await interaction.followup.send("✅ Danke für dein Feedback!", ephemeral=True)


# ── Feedback Select View ───────────────────────────────────────────────────────
class FeedbackView(discord.ui.View):
    def __init__(self, ticket_data: dict, guild_id: int, feedback_channel_id: int | None, thumb: str | None):
        super().__init__(timeout=86400)
        self.ticket_data = ticket_data
        self.guild_id = guild_id
        self.feedback_channel_id = feedback_channel_id
        self.thumb = thumb

        select = discord.ui.Select(
            placeholder="Bewertung auswählen...",
            options=[
                discord.SelectOption(label="1 Stern",   value="1", emoji="⭐"),
                discord.SelectOption(label="2 Sterne",  value="2", emoji="⭐"),
                discord.SelectOption(label="3 Sterne",  value="3", emoji="⭐"),
                discord.SelectOption(label="4 Sterne",  value="4", emoji="⭐"),
                discord.SelectOption(label="5 Sterne",  value="5", emoji="⭐"),
            ],
            custom_id="feedback_select",
        )
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction: discord.Interaction):
        stars = int(interaction.data["values"][0])
        modal = FeedbackModal(
            stars=stars,
            ticket_data=self.ticket_data,
            guild_id=self.guild_id,
            feedback_channel_id=self.feedback_channel_id,
            thumb=self.thumb,
        )
        await interaction.response.send_modal(modal)


def _default_categories():
    return [
        {"name": "Support",  "emoji": "👤"},
        {"name": "Kauf",     "emoji": "💰"},
        {"name": "Partner",  "emoji": "🤝"},
    ]


def _is_support(member: discord.Member, guild: discord.Guild, settings, ticket=None) -> bool:
    """Prüft ob ein Member Support-Berechtigungen hat (global, claim-rolle, per-Kategorie)."""
    if member.guild_permissions.manage_channels:
        return True
    def _has_role(role_id):
        try:
            r = guild.get_role(int(role_id))
            return r is not None and r in member.roles
        except (ValueError, TypeError):
            return False
    if settings.tickets_support_role and _has_role(settings.tickets_support_role):
        return True
    if getattr(settings, "tickets_claim_role", None) and _has_role(settings.tickets_claim_role):
        return True
    if ticket and ticket.category:
        cats = settings.tickets_categories or []
        cat_data = next((c for c in cats if c.get("name") == ticket.category), {})
        cat_role = cat_data.get("support_role")
        if cat_role and _has_role(cat_role):
            return True
    return False


async def _has_cmd_permission(interaction: discord.Interaction, settings, role_field: str) -> bool:
    """Prüft Slash-Command Berechtigung: Admin ODER tickets_slash_role ODER tickets_support_role ODER tickets_claim_role."""
    member = interaction.user
    guild = interaction.guild

    if member.guild_permissions.manage_channels or member.guild_permissions.administrator:
        return True

    def _has_role(role_id):
        try:
            r = guild.get_role(int(role_id))
            return r is not None and r in member.roles
        except (ValueError, TypeError):
            return False

    # Konfiguriertes Slash-Rollen-Feld (tickets_slash_role)
    role_id = getattr(settings, role_field, None)
    if role_id and _has_role(role_id):
        return True

    # Support-Rolle darf ebenfalls alle Ticket-Commands nutzen
    if getattr(settings, "tickets_support_role", None) and _has_role(settings.tickets_support_role):
        return True

    # Claim-Rolle ebenfalls erlaubt
    if getattr(settings, "tickets_claim_role", None) and _has_role(settings.tickets_claim_role):
        return True

    return False


async def _get_thumbnail(guild, settings) -> str | None:
    if getattr(settings, "tickets_thumbnail", None):
        return settings.tickets_thumbnail
    if guild.icon:
        return guild.icon.url
    return None


async def _generate_html(channel: discord.TextChannel, ticket, guild: discord.Guild) -> bytes:
    messages = []
    async for msg in channel.history(limit=2000, oldest_first=True):
        messages.append(msg)

    rows_html = ""
    for msg in messages:
        avatar = msg.author.display_avatar.url
        content = msg.content or ""
        ts = msg.created_at.strftime("%d.%m.%Y %H:%M")
        embeds_html = ""
        for emb in msg.embeds:
            c = f"#{emb.color.value:06x}" if emb.color else "#5865F2"
            fields = "".join(
                f'<div class="ef"><b>{f.name}</b><p>{f.value}</p></div>'
                for f in emb.fields
            )
            embeds_html += f"""
            <div class="emb" style="border-left:4px solid {c}">
              {f'<div class="et">{emb.title}</div>' if emb.title else ""}
              {f'<div class="ed">{emb.description}</div>' if emb.description else ""}
              {fields}
              {f'<img src="{emb.thumbnail.url}" class="eth">' if emb.thumbnail else ""}
            </div>"""
        rows_html += f"""
        <div class="msg">
          <img class="av" src="{avatar}" onerror="this.src='https://cdn.discordapp.com/embed/avatars/0.png'">
          <div class="mc">
            <div class="mh">
              <span class="un">{msg.author.display_name}</span>
              <span class="ts">{ts}</span>
            </div>
            {f'<p class="txt">{content}</p>' if content else ""}
            {embeds_html}
          </div>
        </div>"""

    creator = guild.get_member(ticket.user_id)
    creator_name = f"@{creator}" if creator else f"<@{ticket.user_id}>"
    claimer = guild.get_member(ticket.claimed_by_id) if ticket.claimed_by_id else None
    claimer_name = f"@{claimer}" if claimer else "Niemand"
    closer = guild.get_member(ticket.closed_by_id) if ticket.closed_by_id else None
    closer_name = f"@{closer}" if closer else "Unbekannt"
    thumb = guild.icon.url if guild.icon else ""
    cat = ticket.category or "Unbekannt"

    html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Transcript - {channel.name}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:#313338;color:#dbdee1;font-family:"gg sans","Noto Sans",Arial,sans-serif;font-size:14px}}
.hdr{{background:#1e1f22;padding:20px 24px;display:flex;align-items:center;gap:16px;border-bottom:1px solid #2b2d31}}
.hdr img{{width:48px;height:48px;border-radius:50%}}
.hdr h1{{font-size:18px;font-weight:700;color:#f2f3f5}}
.hdr p{{color:#949ba4;font-size:13px}}
.info{{background:#2b2d31;padding:16px 24px;border-left:4px solid #5865F2;margin:16px 24px;border-radius:4px}}
.info-row{{display:flex;gap:24px;flex-wrap:wrap;margin-top:8px}}
.ii{{display:flex;align-items:center;gap:6px;color:#b5bac1;font-size:13px}}
.ii strong{{color:#dbdee1}}
.msgs{{padding:0 24px 24px}}
.msg{{display:flex;gap:12px;padding:4px 0;margin-bottom:4px}}
.av{{width:36px;height:36px;border-radius:50%;flex-shrink:0;margin-top:2px}}
.mc{{flex:1}}
.mh{{display:flex;align-items:baseline;gap:8px;margin-bottom:2px}}
.un{{font-weight:600;color:#f2f3f5}}
.ts{{color:#949ba4;font-size:11px}}
.txt{{color:#dbdee1;line-height:1.5}}
.emb{{background:#2b2d31;border-radius:4px;padding:12px;margin-top:4px;max-width:500px}}
.et{{font-weight:700;font-size:15px;color:#f2f3f5;margin-bottom:6px}}
.ed{{color:#dbdee1;font-size:13px;line-height:1.5;white-space:pre-wrap}}
.ef{{margin-top:8px}}
.ef b{{color:#b5bac1;font-size:12px;font-weight:700;text-transform:uppercase}}
.ef p{{color:#dbdee1;font-size:13px;margin-top:2px}}
.eth{{width:80px;height:80px;border-radius:4px;float:right;margin-left:12px;object-fit:cover}}
</style>
</head>
<body>
<div class="hdr">
  {f'<img src="{thumb}" alt="">' if thumb else ""}
  <div><h1>📝 Ticket Transcript</h1><p>{guild.name} · {channel.name}</p></div>
</div>
<div class="info">
  <strong>Ticket #{ticket.id}</strong>
  <div class="info-row">
    <div class="ii">📋 Kategorie: <strong>{cat}</strong></div>
    <div class="ii">👤 Erstellt von: <strong>{creator_name}</strong></div>
    <div class="ii">🔴 Geschlossen von: <strong>{closer_name}</strong></div>
    <div class="ii">🟢 Geclaimed von: <strong>{claimer_name}</strong></div>
    <div class="ii">🕐 Erstellt: <strong>{ticket.created_at.strftime('%d. %B %Y %H:%M')}</strong></div>
  </div>
</div>
<div class="msgs">
  {rows_html or '<p style="color:#949ba4;padding:16px 0">Keine Nachrichten.</p>'}
</div>
</body>
</html>"""
    return html.encode("utf-8")


# ── Views ─────────────────────────────────────────────────────────────────────

class CategorySelect(discord.ui.Select):
    def __init__(self, categories: list):
        opts = []
        seen_values = set()
        for i, c in enumerate(categories[:25]):
            name = (c.get("name") or f"Kategorie {i+1}").strip()[:100]
            # Eindeutigen Value sicherstellen (Index anhängen bei Duplikat)
            base_val = name[:97]
            value = base_val if base_val not in seen_values else f"{base_val[:94]}_{i}"
            seen_values.add(value)
            opts.append(discord.SelectOption(
                label=name or f"Kategorie {i+1}",
                value=value,
                description=(c.get("desc") or "")[:100] or None,
                emoji=c.get("emoji") or None,
            ))
        if not opts:
            opts = [discord.SelectOption(label="Support", value="Support", emoji="📋")]
        super().__init__(
            placeholder="Kategorie auswählen...",
            custom_id="ticket_cat_select",
            options=opts,
        )

    async def callback(self, interaction: discord.Interaction):
        selected_value = self.values[0]
        settings = await get_guild_settings(interaction.guild.id)
        cats = settings.tickets_categories or _default_categories()
        # Kategorie per Name oder Value finden
        cat_data = next(
            (c for c in cats if (c.get("name") or "").strip()[:97] == selected_value[:97]
             or c.get("name") == selected_value),
            {}
        )
        category_name = cat_data.get("name") or selected_value
        await _create_ticket(interaction, category_name, cat_data)


class TicketPanelView(discord.ui.View):
    def __init__(self, categories: list):
        super().__init__(timeout=None)
        self.add_item(CategorySelect(categories))


class TicketPanelDefaultView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(CategorySelect(_default_categories()))


class TicketControlView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Schließen", style=discord.ButtonStyle.danger,   emoji="🔴", custom_id="tkt_close")
    async def close_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await _close_ticket(interaction)

    @discord.ui.button(label="Claimen",   style=discord.ButtonStyle.primary,  emoji="🔵", custom_id="tkt_claim")
    async def claim_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await _claim_ticket(interaction)

    @discord.ui.button(label="Unclaim",   style=discord.ButtonStyle.success,  emoji="🟢", custom_id="tkt_unclaim")
    async def unclaim_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await _unclaim_ticket(interaction)


# ── Core functions ─────────────────────────────────────────────────────────────

async def _create_ticket(interaction: discord.Interaction, category: str, cat_data: dict = None):
    try:
        await interaction.response.defer(ephemeral=True)
    except Exception:
        return

    guild    = interaction.guild
    settings = await get_guild_settings(guild.id)
    cat_data = cat_data or {}

    if not settings.tickets_enabled:
        await interaction.followup.send("Das Ticket-System ist deaktiviert.", ephemeral=True)
        return

    async with AsyncSessionLocal() as session:
        r = await session.execute(
            select(func.count(Ticket.id)).where(
                Ticket.guild_id == guild.id,
                Ticket.user_id  == interaction.user.id,
                Ticket.status   == "open",
            )
        )
        open_count = r.scalar() or 0

    max_per_user = settings.tickets_max_per_user or 1
    if open_count >= max_per_user:
        async with AsyncSessionLocal() as session:
            r2 = await session.execute(
                select(Ticket).where(
                    Ticket.guild_id == guild.id,
                    Ticket.user_id  == interaction.user.id,
                    Ticket.status   == "open",
                )
            )
            existing = r2.scalars().first()
        ch = guild.get_channel(existing.channel_id) if existing else None
        msg = f"Du hast bereits {open_count} offenes Ticket{'s' if open_count > 1 else ''}"
        if ch:
            msg += f": {ch.mention}"
        if max_per_user > 1:
            msg += f"\nMaximum: {max_per_user} gleichzeitige Tickets"
        await interaction.followup.send(msg, ephemeral=True)
        return

    # Per-Kategorie Kanal/Rolle überschreibt globale Einstellung
    raw_cat_id = cat_data.get("category_id") or ""
    raw_role_id = cat_data.get("support_role") or ""
    try:
        cat_channel_id = int(raw_cat_id) if str(raw_cat_id).strip().isdigit() else (settings.tickets_category or 0)
    except (ValueError, TypeError):
        cat_channel_id = settings.tickets_category or 0
    try:
        role_id = int(raw_role_id) if str(raw_role_id).strip().isdigit() else (settings.tickets_support_role or 0)
    except (ValueError, TypeError):
        role_id = settings.tickets_support_role or 0

    ticket_cat   = guild.get_channel(cat_channel_id) if cat_channel_id else None
    support_role = guild.get_role(role_id) if role_id else None

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user:   discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
        guild.me:           discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True, manage_messages=True),
    }
    if support_role:
        overwrites[support_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

    safe = interaction.user.name.lower().replace(" ", "-")[:20]
    ticket_ch = await guild.create_text_channel(
        name=f"ticket-{safe}",
        category=ticket_cat,
        overwrites=overwrites,
        topic=f"Ticket von {interaction.user} | Kategorie: {category}",
    )

    async with AsyncSessionLocal() as session:
        t = Ticket(
            guild_id=guild.id, channel_id=ticket_ch.id,
            user_id=interaction.user.id, category=category,
        )
        session.add(t)
        await session.commit()
        await session.refresh(t)

    thumb = await _get_thumbnail(guild, settings)

    # Per-Kategorie Embed-Werte überschreiben globale Einstellungen
    embed_title = cat_data.get("embed_title") or getattr(settings, "tickets_embed_title", None) or "Ticket erstellt"
    embed_desc  = cat_data.get("embed_desc")  or getattr(settings, "tickets_embed_desc",  None) or "Willkommen in deinem Ticket!"
    raw_color   = cat_data.get("embed_color") or getattr(settings, "tickets_embed_color", None) or "#57F287"
    try:
        embed_color = int(raw_color.lstrip("#"), 16)
    except Exception:
        embed_color = 0x57F287

    embed = discord.Embed(
        title=embed_title,
        description=embed_desc,
        color=discord.Color(embed_color),
        timestamp=datetime.utcnow(),
    )
    cat_emoji = getattr(settings, "tickets_cat_emoji", None) or "📋"
    user_emoji = getattr(settings, "tickets_user_emoji", None) or "👤"
    embed.add_field(name=f"{cat_emoji} Kategorie",   value=category,                inline=True)
    embed.add_field(name=f"{user_emoji} Erstellt von", value=interaction.user.mention, inline=True)
    if thumb:
        embed.set_thumbnail(url=thumb)

    ping = interaction.user.mention
    if support_role:
        ping += f" {support_role.mention}"

    await ticket_ch.send(content=ping, embed=embed, view=TicketControlView())
    await interaction.followup.send(f"✅ Dein Ticket: {ticket_ch.mention}", ephemeral=True)


async def _close_ticket(interaction: discord.Interaction):
    try:
        await interaction.response.defer()
    except Exception:
        return

    channel  = interaction.channel
    guild    = interaction.guild
    settings = await get_guild_settings(guild.id)

    async with AsyncSessionLocal() as session:
        r = await session.execute(
            select(Ticket).where(Ticket.channel_id == channel.id, Ticket.status == "open")
        )
        ticket = r.scalar_one_or_none()

    if not ticket:
        try:
            await interaction.followup.send("Kein offenes Ticket in diesem Kanal.", ephemeral=True)
        except Exception:
            pass
        return

    support_role = guild.get_role(settings.tickets_support_role) if settings.tickets_support_role else None
    is_support   = _is_support(interaction.user, guild, settings, ticket)
    is_owner     = ticket.user_id == interaction.user.id

    if not (is_support or is_owner):
        await interaction.followup.send("Keine Berechtigung.", ephemeral=True)
        return

    await interaction.followup.send("🔄 Ticket wird geschlossen, Transcript wird erstellt...")

    try:
        html_bytes = await _generate_html(channel, ticket, guild)
    except Exception:
        html_bytes = b"<p>Transcript konnte nicht erstellt werden.</p>"

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Ticket).where(Ticket.channel_id == channel.id).values(
                status="closed",
                closed_at=datetime.utcnow(),
                closed_by_id=interaction.user.id,
            )
        )
        await session.commit()

    async with AsyncSessionLocal() as session:
        r = await session.execute(select(Ticket).where(Ticket.channel_id == channel.id))
        ticket = r.scalar_one_or_none()

    thumb   = await _get_thumbnail(guild, settings)
    creator = guild.get_member(ticket.user_id)
    claimer = guild.get_member(ticket.claimed_by_id) if ticket.claimed_by_id else None
    closer  = interaction.user

    log_embed = discord.Embed(title="📝 Ticket Transcript", color=discord.Color(0x5865F2), timestamp=datetime.utcnow())
    log_embed.add_field(name="📋 Kategorie",      value=ticket.category or "Unbekannt",          inline=False)
    log_embed.add_field(name="👤 Erstellt von",   value=f"@{creator}" if creator else f"<@{ticket.user_id}>", inline=False)
    log_embed.add_field(name="🔴 Geschlossen von", value=f"@{closer}",                             inline=False)
    log_embed.add_field(name="🟢 Geclaimed von",  value=f"@{claimer}" if claimer else "Niemand",  inline=False)
    if thumb:
        log_embed.set_thumbnail(url=thumb)

    transcript_file = discord.File(fp=io.BytesIO(html_bytes), filename=f"transcript-{channel.name}.html")

    if settings.tickets_log_channel:
        log_ch = guild.get_channel(settings.tickets_log_channel)
        if log_ch:
            try:
                await log_ch.send(embed=log_embed, file=transcript_file)
            except Exception:
                pass

    # Nachrichten zählen vor dem Löschen
    try:
        msg_count = len([m async for m in channel.history(limit=500)])
    except Exception:
        msg_count = 0

    if creator:
        try:
            dm_file = discord.File(fp=io.BytesIO(html_bytes), filename=f"transcript-{channel.name}.html")
            dm_embed = discord.Embed(
                title="📋 Dein Ticket Transcript",
                description="Hier ist das Transcript deines geschlossenen Tickets zur Einsicht.",
                color=discord.Color(0x5865F2),
                timestamp=datetime.utcnow(),
            )
            if thumb:
                dm_embed.set_thumbnail(url=thumb)
            dm_embed.add_field(name="📁 Kategorie",      value=ticket.category or "Support", inline=False)
            dm_embed.add_field(name="🔒 Geschlossen von", value=f"@{closer}",                inline=False)
            dm_embed.set_footer(text="Vielen Dank für dein Feedback!")
            await creator.send(embed=dm_embed, file=dm_file)
        except Exception:
            pass

        # Feedback-DM nur wenn für diese Kategorie aktiviert
        cat_obj = next(
            (c for c in (settings.tickets_categories or []) if isinstance(c, dict) and c.get("name") == ticket.category),
            None,
        )
        send_feedback = cat_obj.get("feedback", False) if cat_obj else False
        if send_feedback:
            try:
                fb_embed = discord.Embed(
                    title="📝 Wie war dein Support-Erlebnis?",
                    description="Bitte bewerte deinen Support, indem du eine Sternebewertung auswählst.",
                    color=discord.Color(0xFFD700),
                    timestamp=datetime.utcnow(),
                )
                if thumb:
                    fb_embed.set_thumbnail(url=thumb)
                fb_embed.add_field(name="📁 Kategorie",   value=ticket.category or "Support", inline=False)
                fb_embed.add_field(name="💬 Nachrichten", value=str(msg_count),                inline=False)
                fb_embed.set_footer(text="Vielen Dank für dein Feedback!")
                feedback_ch_id = getattr(settings, "tickets_feedback_channel", None)
                view = FeedbackView(
                    ticket_data={"msg_count": msg_count},
                    guild_id=guild.id,
                    feedback_channel_id=int(feedback_ch_id) if feedback_ch_id else None,
                    thumb=thumb,
                )
                await creator.send(embed=fb_embed, view=view)
            except Exception:
                pass

    await asyncio.sleep(3)
    try:
        await channel.delete(reason=f"Ticket geschlossen von {closer}")
    except Exception:
        pass


async def _claim_ticket(interaction: discord.Interaction):
    try:
        await interaction.response.defer(ephemeral=True)
    except Exception:
        return

    guild    = interaction.guild
    settings = await get_guild_settings(guild.id)

    async with AsyncSessionLocal() as session:
        r = await session.execute(
            select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
        )
        ticket = r.scalar_one_or_none()

    if not ticket:
        await interaction.followup.send("Kein Ticket in diesem Kanal.", ephemeral=True)
        return

    if not _is_support(interaction.user, guild, settings, ticket):
        await interaction.followup.send("Nur Support-Mitglieder können claimen.", ephemeral=True)
        return

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Ticket).where(Ticket.channel_id == interaction.channel.id)
            .values(claimed_by_id=interaction.user.id)
        )
        await session.commit()

    await interaction.channel.send(
        embed=discord.Embed(
            description=f"🔵 **{interaction.user.mention}** hat dieses Ticket übernommen.",
            color=discord.Color(0x5865F2), timestamp=datetime.utcnow(),
        )
    )
    await interaction.followup.send("Du hast dieses Ticket geclaimed.", ephemeral=True)


async def _unclaim_ticket(interaction: discord.Interaction):
    try:
        await interaction.response.defer(ephemeral=True)
    except Exception:
        return

    async with AsyncSessionLocal() as session:
        r = await session.execute(
            select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
        )
        ticket = r.scalar_one_or_none()

    if not ticket:
        await interaction.followup.send("Kein Ticket in diesem Kanal.", ephemeral=True)
        return

    if ticket.claimed_by_id != interaction.user.id and not interaction.user.guild_permissions.manage_channels:
        await interaction.followup.send("Du hast dieses Ticket nicht geclaimed.", ephemeral=True)
        return

    async with AsyncSessionLocal() as session:
        await session.execute(
            update(Ticket).where(Ticket.channel_id == interaction.channel.id).values(claimed_by_id=None)
        )
        await session.commit()

    await interaction.channel.send(
        embed=discord.Embed(
            description=f"🟢 **{interaction.user.mention}** hat dieses Ticket freigegeben. Ein anderer Supporter kann es jetzt claimen.",
            color=discord.Color(0x57F287), timestamp=datetime.utcnow(),
        )
    )
    await interaction.followup.send("Ticket freigegeben.", ephemeral=True)


# ── Cog ───────────────────────────────────────────────────────────────────────

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.add_view(TicketControlView())
        bot.add_view(TicketPanelDefaultView())

    # ── /ticketpanel ──────────────────────────────────────────────────────────
    @app_commands.command(name="ticketpanel", description="Sendet das Ticket-Panel in einen Kanal")
    @app_commands.default_permissions(administrator=True)
    async def ticket_panel(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        try:
            await interaction.response.defer(ephemeral=True)
            ch       = channel or interaction.channel
            settings = await get_guild_settings(interaction.guild.id)
            raw_cats = settings.tickets_categories or _default_categories()
            # Ungültige Kategorien filtern (leere Namen → Discord Select braucht min. 1 Zeichen)
            cats = [c for c in raw_cats if isinstance(c, dict) and c.get("name", "").strip()]
            if not cats:
                cats = _default_categories()
            thumb = await _get_thumbnail(interaction.guild, settings)

            title     = getattr(settings, "tickets_panel_title", None) or "Ticket-System"
            desc      = getattr(settings, "tickets_panel_desc",  None) or "Wähle eine Kategorie für dein Anliegen:"
            warning   = getattr(settings, "tickets_warning",     None) or "⚠ Missbrauch führt zu einem Bann!"
            footer    = getattr(settings, "tickets_panel_footer", None)
            image     = getattr(settings, "tickets_panel_image",  None)
            raw_color = getattr(settings, "tickets_panel_color",  None) or "#5865F2"
            try:
                panel_color = int(raw_color.lstrip("#"), 16)
            except Exception:
                panel_color = 0x5865F2

            embed = discord.Embed(
                title=title,
                description=desc,
                color=discord.Color(panel_color),
                timestamp=datetime.utcnow(),
            )
            if thumb:
                embed.set_thumbnail(url=thumb)
            if image:
                embed.set_image(url=image)
            if footer:
                embed.set_footer(text=footer)
            if warning:
                embed.add_field(name="\u200b", value=warning, inline=False)

            view = TicketPanelView(cats)
            msg  = await ch.send(embed=embed, view=view)

            async with AsyncSessionLocal() as session:
                from sqlalchemy import text
                await session.execute(
                    text("UPDATE guild_settings SET tickets_panel_channel=:ch, tickets_panel_message_id=:mid WHERE id=:gid"),
                    {"ch": ch.id, "mid": msg.id, "gid": interaction.guild.id},
                )
                await session.commit()

            await interaction.followup.send(f"✅ Ticket-Panel in {ch.mention} gesendet.", ephemeral=True)

        except Exception as e:
            try:
                await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)
            except Exception:
                pass

    # ── /add ──────────────────────────────────────────────────────────────────
    @app_commands.command(name="add", description="Fügt einen User zum Ticket hinzu")
    async def ticket_add(self, interaction: discord.Interaction, user: discord.Member):
        try:
            await interaction.response.defer(ephemeral=True)
            settings = await get_guild_settings(interaction.guild.id)
            if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
                await interaction.followup.send("❌ Keine Berechtigung.", ephemeral=True)
                return
            async with AsyncSessionLocal() as session:
                r = await session.execute(
                    select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
                )
                ticket = r.scalar_one_or_none()
            if not ticket:
                await interaction.followup.send("❌ Kein offenes Ticket in diesem Kanal.", ephemeral=True)
                return
            await interaction.channel.set_permissions(user, read_messages=True, send_messages=True)
            await interaction.channel.send(
                embed=discord.Embed(
                    description=f"👤 {user.mention} wurde von {interaction.user.mention} hinzugefügt.",
                    color=discord.Color(0x57F287),
                )
            )
            await interaction.followup.send(f"✅ {user.mention} hinzugefügt.", ephemeral=True)
        except Exception as e:
            try:
                await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)
            except Exception:
                pass

    # ── /remove ───────────────────────────────────────────────────────────────
    @app_commands.command(name="remove", description="Entfernt einen User aus dem Ticket")
    async def ticket_remove(self, interaction: discord.Interaction, user: discord.Member):
        try:
            await interaction.response.defer(ephemeral=True)
            settings = await get_guild_settings(interaction.guild.id)
            if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
                await interaction.followup.send("❌ Keine Berechtigung.", ephemeral=True)
                return
            async with AsyncSessionLocal() as session:
                r = await session.execute(
                    select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
                )
                ticket = r.scalar_one_or_none()
            if not ticket:
                await interaction.followup.send("❌ Kein offenes Ticket in diesem Kanal.", ephemeral=True)
                return
            if ticket.user_id == user.id:
                await interaction.followup.send("❌ Der Ticket-Ersteller kann nicht entfernt werden.", ephemeral=True)
                return
            await interaction.channel.set_permissions(user, overwrite=None)
            await interaction.channel.send(
                embed=discord.Embed(
                    description=f"🚫 {user.mention} wurde von {interaction.user.mention} entfernt.",
                    color=discord.Color(0xED4245),
                )
            )
            await interaction.followup.send(f"✅ {user.mention} entfernt.", ephemeral=True)
        except Exception as e:
            try:
                await interaction.followup.send(f"❌ Fehler: {e}", ephemeral=True)
            except Exception:
                pass

    # ── /close ────────────────────────────────────────────────────────────────
    @app_commands.command(name="close", description="Schließt das aktuelle Ticket")
    async def close(self, interaction: discord.Interaction):
        async with AsyncSessionLocal() as session:
            r = await session.execute(
                select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
            )
            ticket = r.scalar_one_or_none()
        if not ticket:
            await interaction.response.send_message("Kein offenes Ticket in diesem Kanal.", ephemeral=True)
            return
        await _close_ticket(interaction)

    # ── /closerequest ─────────────────────────────────────────────────────────
    @app_commands.command(name="closerequest", description="Sendet eine Schließungsanfrage an den Ersteller")
    async def closerequest(self, interaction: discord.Interaction):
        settings = await get_guild_settings(interaction.guild.id)
        if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
            await interaction.response.send_message("Keine Berechtigung.", ephemeral=True)
            return
        async with AsyncSessionLocal() as session:
            r = await session.execute(
                select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
            )
            ticket = r.scalar_one_or_none()
        if not ticket:
            await interaction.response.send_message("Kein Ticket in diesem Kanal.", ephemeral=True)
            return
        await interaction.response.send_message(
            embed=discord.Embed(
                description=f"👋 <@{ticket.user_id}> — {interaction.user.mention} möchte dieses Ticket schließen.\nWenn du fertig bist, klicke auf **Schließen**.",
                color=discord.Color.orange(),
            )
        )

    # ── /autoclose ────────────────────────────────────────────────────────────
    @app_commands.command(name="autoclose", description="Schließt das Ticket automatisch in 24h")
    async def autoclose(self, interaction: discord.Interaction):
        settings = await get_guild_settings(interaction.guild.id)
        if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
            await interaction.response.send_message("Keine Berechtigung.", ephemeral=True)
            return
        async with AsyncSessionLocal() as session:
            r = await session.execute(
                select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
            )
            ticket = r.scalar_one_or_none()
        if not ticket:
            await interaction.response.send_message("Kein Ticket in diesem Kanal.", ephemeral=True)
            return

        await interaction.response.send_message(
            embed=discord.Embed(
                description="⏰ Dieses Ticket wird in **24 Stunden** automatisch geschlossen.",
                color=discord.Color.orange(),
            )
        )

        ch_id  = interaction.channel.id
        guild  = interaction.guild
        caller = interaction.user

        async def _auto():
            await asyncio.sleep(86400)
            ch = guild.get_channel(ch_id)
            if not ch:
                return
            async with AsyncSessionLocal() as session:
                r = await session.execute(select(Ticket).where(Ticket.channel_id == ch_id, Ticket.status == "open"))
                t = r.scalar_one_or_none()
            if t:
                async with AsyncSessionLocal() as session:
                    await session.execute(
                        update(Ticket).where(Ticket.channel_id == ch_id).values(
                            status="closed", closed_at=datetime.utcnow(), closed_by_id=caller.id
                        )
                    )
                    await session.commit()
                try:
                    await ch.delete(reason="Autoclose nach 24h")
                except Exception:
                    pass

        asyncio.create_task(_auto())

    # ── /claimstats ───────────────────────────────────────────────────────────
    @app_commands.command(name="claimstats", description="Zeigt Claim-Statistiken an")
    async def claimstats(self, interaction: discord.Interaction, user: discord.Member = None):
        settings = await get_guild_settings(interaction.guild.id)
        if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
            await interaction.response.send_message("Keine Berechtigung.", ephemeral=True)
            return
        await interaction.response.defer()
        target = user or interaction.user

        async with AsyncSessionLocal() as session:
            r = await session.execute(
                select(Ticket).where(Ticket.guild_id == interaction.guild.id, Ticket.claimed_by_id == target.id)
            )
            claimed = r.scalars().all()

        async with AsyncSessionLocal() as session:
            r2 = await session.execute(
                select(Ticket).where(
                    Ticket.guild_id == interaction.guild.id,
                    Ticket.status   == "open",
                    Ticket.claimed_by_id == None,  # noqa
                )
            )
            unclaimed = r2.scalars().all()

        total          = len(claimed)
        open_claimed   = sum(1 for t in claimed if t.status == "open")
        closed_claimed = sum(1 for t in claimed if t.status == "closed")

        settings = await get_guild_settings(interaction.guild.id)
        thumb    = await _get_thumbnail(interaction.guild, settings)

        embed = discord.Embed(title="🤝 Claim-Statistiken", color=discord.Color(0x5865F2), timestamp=datetime.utcnow())
        embed.add_field(name="📋 Gesamt geclaimed",     value=str(total),          inline=False)
        embed.add_field(name="🟢 Offen geclaimed",      value=str(open_claimed),   inline=False)
        embed.add_field(name="🔴 Geschlossen geclaimed", value=str(closed_claimed), inline=False)
        embed.add_field(name="⏰ Unclaimed Tickets",    value=str(len(unclaimed)), inline=False)
        embed.set_footer(text=f"Statistiken für {target.name} • {datetime.utcnow().strftime('%d. %B %Y')}")
        if thumb:
            embed.set_thumbnail(url=thumb)

        await interaction.followup.send(embed=embed)

    # ── /rename ───────────────────────────────────────────────────────────────
    @app_commands.command(name="rename", description="Benennt das Ticket um")
    async def rename(self, interaction: discord.Interaction, name: str):
        settings = await get_guild_settings(interaction.guild.id)
        if not await _has_cmd_permission(interaction, settings, "tickets_slash_role"):
            await interaction.response.send_message("Keine Berechtigung.", ephemeral=True)
            return
        async with AsyncSessionLocal() as session:
            r = await session.execute(
                select(Ticket).where(Ticket.channel_id == interaction.channel.id, Ticket.status == "open")
            )
            ticket = r.scalar_one_or_none()
        if not ticket:
            await interaction.response.send_message("Kein Ticket in diesem Kanal.", ephemeral=True)
            return
        safe = name.lower().replace(" ", "-")[:50]
        await interaction.channel.edit(name=f"ticket-{safe}")
        await interaction.response.send_message(f"✅ Umbenannt zu **ticket-{safe}**.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Tickets(bot))
