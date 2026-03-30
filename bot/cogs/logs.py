import discord
from discord.ext import commands
from bot.utils.helpers import get_guild_settings
from datetime import datetime


ENABLED_EVENTS = {
    "message_delete", "message_edit", "message_bulk_delete",
    "member_join", "member_remove", "member_ban", "member_unban",
    "member_update_nickname", "member_update_roles",
    "role_create", "role_delete", "role_update",
    "channel_create", "channel_delete", "channel_update",
    "voice_join", "voice_leave", "voice_move",
    "guild_update", "emoji_update",
    "invite_create", "invite_delete",
}


_EVENT_CHANNEL_MAP = {
    "role_create":             "role_log_channel",
    "role_delete":             "role_log_channel",
    "role_update":             "role_log_channel",
    "member_update_roles":     "role_log_channel",
    "member_join":             "joinleave_log_channel",
    "member_remove":           "joinleave_log_channel",
    "voice_join":              "voice_log_channel",
    "voice_leave":             "voice_log_channel",
    "voice_move":              "voice_log_channel",
    "message_delete":          "message_log_channel",
    "message_edit":            "message_log_channel",
    "message_bulk_delete":     "message_log_channel",
    "ghostping":               "ghostping_log_channel",
    "member_ban":              "ban_kick_log_channel",
    "member_unban":            "ban_kick_log_channel",
    "channel_create":          "channel_log_channel",
    "channel_delete":          "channel_log_channel",
    "channel_update":          "channel_log_channel",
    "member_update_nickname":  "nickname_log_channel",
    "guild_update":            "server_log_channel",
    "emoji_update":            "server_log_channel",
}


def log_embed(title: str, description: str, color: discord.Color = discord.Color.blurple()) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color, timestamp=datetime.utcnow())
    return embed


class ServerLogs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _get_log_channel(self, guild_id: int, event: str):
        settings = await get_guild_settings(guild_id)
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return None

        specific_attr = _EVENT_CHANNEL_MAP.get(event)
        if specific_attr:
            specific_id = getattr(settings, specific_attr, None)
            if specific_id:
                ch = guild.get_channel(specific_id)
                if ch:
                    return ch

        if settings.log_channel:
            events = settings.log_events or {}
            if events.get(event, True):
                return guild.get_channel(settings.log_channel)

        return None

    async def _log(self, guild_id: int, event: str, embed: discord.Embed):
        ch = await self._get_log_channel(guild_id, event)
        if ch:
            try:
                await ch.send(embed=embed)
            except Exception:
                pass

    # ── Messages ──────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if not message.guild or message.author.bot:
            return
        embed = log_embed("Nachricht geloscht", f"**Kanal:** {message.channel.mention}\n**Autor:** {message.author.mention}\n**Inhalt:** {message.content[:500] or 'Kein Text'}", discord.Color.red())
        await self._log(message.guild.id, "message_delete", embed)

        if message.mentions or message.role_mentions:
            ghost_embed = log_embed(
                "👻 Ghostping",
                f"**Nutzer:** {message.author.mention}\n**Kanal:** {message.channel.mention}\n"
                f"**Gepingte User:** {', '.join(m.mention for m in message.mentions[:5])}\n"
                f"**Nachricht:** {message.content[:300] or 'Kein Text'}",
                discord.Color.dark_orange()
            )
            await self._log(message.guild.id, "ghostping", ghost_embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if not before.guild or before.author.bot or before.content == after.content:
            return
        embed = log_embed("Nachricht bearbeitet", f"**Kanal:** {before.channel.mention}\n**Autor:** {before.author.mention}\n**Vorher:** {before.content[:400]}\n**Nachher:** {after.content[:400]}", discord.Color.orange())
        embed.add_field(name="Link", value=f"[Zur Nachricht]({after.jump_url})", inline=False)
        await self._log(before.guild.id, "message_edit", embed)

    @commands.Cog.listener()
    async def on_bulk_message_delete(self, messages: list):
        if not messages or not messages[0].guild:
            return
        embed = log_embed("Massen-Loschung", f"**Kanal:** {messages[0].channel.mention}\n**Anzahl:** {len(messages)} Nachrichten geloscht", discord.Color.dark_red())
        await self._log(messages[0].guild.id, "message_bulk_delete", embed)

    # ── Members ───────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        embed = log_embed("Mitglied beigetreten", f"{member.mention} ({member})\n**ID:** {member.id}\n**Account erstellt:** {member.created_at.strftime('%d.%m.%Y')}", discord.Color.green())
        embed.set_thumbnail(url=member.display_avatar.url)
        await self._log(member.guild.id, "member_join", embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        embed = log_embed("Mitglied verlassen", f"{member.mention} ({member})\n**ID:** {member.id}\n**Rollen:** {', '.join(r.name for r in member.roles[1:]) or 'Keine'}", discord.Color.red())
        embed.set_thumbnail(url=member.display_avatar.url)
        await self._log(member.guild.id, "member_remove", embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User):
        embed = log_embed("Mitglied gebannt", f"{user.mention} ({user})\n**ID:** {user.id}", discord.Color.dark_red())
        await self._log(guild.id, "member_ban", embed)

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User):
        embed = log_embed("Mitglied entbannt", f"{user.mention} ({user})\n**ID:** {user.id}", discord.Color.green())
        await self._log(guild.id, "member_unban", embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.nick != after.nick:
            embed = log_embed("Nickname geandert", f"**Nutzer:** {after.mention}\n**Vorher:** {before.nick or before.name}\n**Nachher:** {after.nick or after.name}", discord.Color.blurple())
            await self._log(after.guild.id, "member_update_nickname", embed)

        added = [r for r in after.roles if r not in before.roles]
        removed = [r for r in before.roles if r not in after.roles]
        if added or removed:
            desc = f"**Nutzer:** {after.mention}"
            if added:
                desc += f"\n**Hinzugefugt:** {', '.join(r.mention for r in added)}"
            if removed:
                desc += f"\n**Entfernt:** {', '.join(r.mention for r in removed)}"
            embed = log_embed("Rollen geandert", desc, discord.Color.blurple())
            await self._log(after.guild.id, "member_update_roles", embed)

    # ── Roles ─────────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role):
        embed = log_embed("Rolle erstellt", f"**Name:** {role.mention}\n**ID:** {role.id}", discord.Color.green())
        await self._log(role.guild.id, "role_create", embed)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role):
        embed = log_embed("Rolle geloscht", f"**Name:** {role.name}\n**ID:** {role.id}", discord.Color.red())
        await self._log(role.guild.id, "role_delete", embed)

    @commands.Cog.listener()
    async def on_guild_role_update(self, before: discord.Role, after: discord.Role):
        if before.name != after.name:
            embed = log_embed("Rolle umbenannt", f"**Vorher:** {before.name}\n**Nachher:** {after.name}", discord.Color.orange())
            await self._log(after.guild.id, "role_update", embed)

    # ── Channels ──────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        embed = log_embed("Kanal erstellt", f"**Name:** #{channel.name}\n**ID:** {channel.id}", discord.Color.green())
        await self._log(channel.guild.id, "channel_create", embed)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        embed = log_embed("Kanal geloscht", f"**Name:** #{channel.name}\n**ID:** {channel.id}", discord.Color.red())
        await self._log(channel.guild.id, "channel_delete", embed)

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before, after):
        if before.name != after.name:
            embed = log_embed("Kanal umbenannt", f"**Vorher:** #{before.name}\n**Nachher:** #{after.name}", discord.Color.orange())
            await self._log(after.guild.id, "channel_update", embed)

    # ── Voice ─────────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if before.channel is None and after.channel is not None:
            embed = log_embed("Voice beigetreten", f"{member.mention} ist **#{after.channel.name}** beigetreten", discord.Color.green())
            await self._log(member.guild.id, "voice_join", embed)
        elif before.channel is not None and after.channel is None:
            embed = log_embed("Voice verlassen", f"{member.mention} hat **#{before.channel.name}** verlassen", discord.Color.red())
            await self._log(member.guild.id, "voice_leave", embed)
        elif before.channel != after.channel:
            embed = log_embed("Voice gewechselt", f"{member.mention}: **#{before.channel.name}** → **#{after.channel.name}**", discord.Color.blurple())
            await self._log(member.guild.id, "voice_move", embed)

    # ── Guild ─────────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild):
        if before.name != after.name:
            embed = log_embed("Server umbenannt", f"**Vorher:** {before.name}\n**Nachher:** {after.name}", discord.Color.blurple())
            await self._log(after.id, "guild_update", embed)

    @commands.Cog.listener()
    async def on_guild_emojis_update(self, guild: discord.Guild, before, after):
        added = [e for e in after if e not in before]
        removed = [e for e in before if e not in after]
        if added:
            embed = log_embed("Emoji hinzugefugt", " ".join(str(e) for e in added), discord.Color.green())
            await self._log(guild.id, "emoji_update", embed)
        if removed:
            embed = log_embed("Emoji entfernt", ", ".join(e.name for e in removed), discord.Color.red())
            await self._log(guild.id, "emoji_update", embed)

    # ── Invites ───────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        embed = log_embed("Einladung erstellt", f"**Code:** {invite.code}\n**Ersteller:** {invite.inviter.mention if invite.inviter else 'Unbekannt'}\n**Kanal:** {invite.channel.mention}", discord.Color.green())
        await self._log(invite.guild.id, "invite_create", embed)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        embed = log_embed("Einladung geloscht", f"**Code:** {invite.code}\n**Kanal:** {invite.channel.mention}", discord.Color.red())
        await self._log(invite.guild.id, "invite_delete", embed)


async def setup(bot):
    await bot.add_cog(ServerLogs(bot))
