import discord
import time
from discord.ext import commands
from bot.utils.helpers import get_guild_settings
from bot.utils.placeholders import parse_placeholders, build_embed_from_config

_recent_events: set[tuple] = set()

def _dedup(guild_id: int, user_id: int, event: str) -> bool:
    bucket = int(time.time()) // 30
    key = (guild_id, user_id, event, bucket)
    if key in _recent_events:
        return True
    _recent_events.add(key)
    if len(_recent_events) > 500:
        _recent_events.clear()
    return False


def _build_embed(settings, prefix: str, member: discord.Member) -> discord.Embed | None:
    guild = member.guild

    title   = getattr(settings, f"{prefix}_title",   None)
    message = getattr(settings, f"{prefix}_message", None)
    banner  = getattr(settings, f"{prefix}_banner",  None)
    color   = getattr(settings, f"{prefix}_color",   None)
    emoji   = getattr(settings, f"{prefix}_emoji",   None)

    if not title and not message and not banner:
        cfg = getattr(settings, f"{prefix}_embed", None)
        return build_embed_from_config(cfg, member, guild) if cfg else None

    color_int = 0x5865F2
    if color:
        try:
            color_int = int(color.lstrip("#"), 16)
        except (ValueError, AttributeError):
            pass

    embed = discord.Embed(color=discord.Color(color_int))

    if title:
        embed.title = parse_placeholders(title, member, guild)

    if message:
        embed.description = parse_placeholders(message, member, guild)

    show_server = getattr(settings, "show_server_field", True)
    show_count  = getattr(settings, "show_member_count", True)
    s_emoji     = getattr(settings, "server_emoji", None) or "🌐"
    m_emoji     = getattr(settings, "members_emoji", None) or "👥"

    if show_server:
        embed.add_field(name=f"{s_emoji} Server", value=guild.name, inline=True)
    if show_count:
        embed.add_field(name=f"{m_emoji} Mitglieder", value=str(guild.member_count), inline=True)

    embed.set_thumbnail(url=member.display_avatar.url)

    if banner:
        resolved_banner = parse_placeholders(banner, member, guild)
        if resolved_banner.startswith("http"):
            embed.set_image(url=resolved_banner)

    return embed


class JoinLeave(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if _dedup(member.guild.id, member.id, "join"):
            return
        settings = await get_guild_settings(member.guild.id)

        # ── Kanal-Willkommensnachricht ────────────────────────────────────────
        if settings.join_enabled and settings.join_channel:
            channel = member.guild.get_channel(int(settings.join_channel))
            if channel:
                embed = _build_embed(settings, "join", member)
                if embed:
                    try:
                        await channel.send(embed=embed)
                    except discord.Forbidden:
                        pass
                else:
                    content = parse_placeholders(settings.join_message or "", member, member.guild) or None
                    if content:
                        try:
                            await channel.send(content=content)
                        except discord.Forbidden:
                            pass

        # ── DM bei Join ───────────────────────────────────────────────────────
        if getattr(settings, "dm_join_enabled", False):
            try:
                guild = member.guild
                e_welcome = getattr(settings, "dm_join_emoji_welcome", None) or "👋"
                e_server  = getattr(settings, "dm_join_emoji_server",  None) or "🏠"
                e_members = getattr(settings, "dm_join_emoji_members", None) or "👥"

                color_int = 0x5865F2
                raw_color = getattr(settings, "dm_join_color", None)
                if raw_color:
                    try:
                        color_int = int(raw_color.lstrip("#"), 16)
                    except (ValueError, AttributeError):
                        pass

                raw_title = getattr(settings, "dm_join_title", None) or f"Willkommen auf {{server}}!"
                raw_msg   = getattr(settings, "dm_join_message", None) or \
                    f"Hey {{user}}, willkommen auf **{{server}}**! 🎉\nWir freuen uns, dich bei uns zu haben."

                title = parse_placeholders(
                    f"{e_welcome} {raw_title}", member, guild
                )
                description = parse_placeholders(raw_msg, member, guild)

                dm_embed = discord.Embed(
                    title       = title,
                    description = description,
                    color       = discord.Color(color_int),
                )

                # Felder
                dm_embed.add_field(name=f"{e_server} **Server**",   value=guild.name,              inline=True)
                dm_embed.add_field(name=f"{e_members} **Mitglieder**", value=str(guild.member_count), inline=True)

                # Thumbnail: konfiguriert oder Server-Icon
                thumb = getattr(settings, "dm_join_thumbnail_url", None)
                if thumb and thumb.startswith("http"):
                    dm_embed.set_thumbnail(url=thumb)
                elif guild.icon:
                    dm_embed.set_thumbnail(url=guild.icon.url)

                # Banner
                banner = getattr(settings, "dm_join_banner_url", None)
                if banner and banner.startswith("http"):
                    dm_embed.set_image(url=banner)

                # Footer
                raw_footer = getattr(settings, "dm_join_footer", None) or guild.name
                dm_embed.set_footer(text=parse_placeholders(raw_footer, member, guild))

                await member.send(embed=dm_embed)
            except discord.Forbidden:
                pass  # DMs deaktiviert
            except Exception:
                pass

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if _dedup(member.guild.id, member.id, "leave"):
            return
        settings = await get_guild_settings(member.guild.id)
        if not settings.leave_enabled or not settings.leave_channel:
            return

        channel = member.guild.get_channel(int(settings.leave_channel))
        if not channel:
            return

        embed = _build_embed(settings, "leave", member)
        if embed:
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                pass
            return

        content = parse_placeholders(settings.leave_message or "", member, member.guild) or None
        if content:
            try:
                await channel.send(content=content)
            except discord.Forbidden:
                pass

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.premium_since is None and after.premium_since is not None:
            settings = await get_guild_settings(after.guild.id)
            if not settings.boost_enabled or not settings.boost_channel:
                return

            channel = after.guild.get_channel(int(settings.boost_channel))
            if not channel:
                return

            embed = _build_embed(settings, "boost", after)
            if embed:
                try:
                    await channel.send(embed=embed)
                except discord.Forbidden:
                    pass
                return

            content = parse_placeholders(settings.boost_message or "", after, after.guild) or None
            if content:
                try:
                    await channel.send(content=content)
                except discord.Forbidden:
                    pass


async def setup(bot):
    await bot.add_cog(JoinLeave(bot))
