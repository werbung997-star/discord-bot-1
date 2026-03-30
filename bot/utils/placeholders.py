import re
import discord
from datetime import datetime


def parse_placeholders(text: str, member: discord.Member = None, guild: discord.Guild = None) -> str:
    if not text:
        return text

    replacements = {}

    if member:
        replacements.update({
            "{user}": str(member),
            "{user.mention}": member.mention,
            "{user.name}": member.name,
            "{user.id}": str(member.id),
            "{user.discriminator}": getattr(member, "discriminator", "0"),
            "{user.avatar}": str(member.display_avatar.url) if member.display_avatar else "",
            "{user.joinedAt}": member.joined_at.strftime("%d.%m.%Y") if member.joined_at else "",
            "{user.createdAt}": member.created_at.strftime("%d.%m.%Y"),
        })

    if guild:
        replacements.update({
            "{server}": guild.name,
            "{server.name}": guild.name,
            "{server.id}": str(guild.id),
            "{memberCount}": str(guild.member_count),
            "{server.memberCount}": str(guild.member_count),
            "{server.icon}": str(guild.icon.url) if guild.icon else "",
            "{server.owner}": str(guild.owner) if guild.owner else "Unbekannt",
        })

    replacements["{date}"] = datetime.now().strftime("%d.%m.%Y")
    replacements["{time}"] = datetime.now().strftime("%H:%M")

    for key, value in replacements.items():
        text = text.replace(key, value)

    return text


def build_embed_from_config(embed_cfg: dict, member: discord.Member = None, guild: discord.Guild = None) -> discord.Embed:
    if not embed_cfg:
        return None

    color_raw = embed_cfg.get("color", "#5865F2").lstrip("#")
    try:
        color = discord.Color(int(color_raw, 16))
    except (ValueError, AttributeError):
        color = discord.Color(0x5865F2)

    embed = discord.Embed(
        title=parse_placeholders(embed_cfg.get("title", ""), member, guild),
        description=parse_placeholders(embed_cfg.get("description", ""), member, guild),
        color=color,
    )

    if embed_cfg.get("author_name"):
        embed.set_author(
            name=parse_placeholders(embed_cfg.get("author_name", ""), member, guild),
            icon_url=parse_placeholders(embed_cfg.get("author_icon", ""), member, guild) or discord.Embed.Empty,
        )

    if embed_cfg.get("footer_text"):
        embed.set_footer(
            text=parse_placeholders(embed_cfg.get("footer_text", ""), member, guild),
            icon_url=parse_placeholders(embed_cfg.get("footer_icon", ""), member, guild) or discord.Embed.Empty,
        )

    if embed_cfg.get("thumbnail"):
        embed.set_thumbnail(url=parse_placeholders(embed_cfg.get("thumbnail", ""), member, guild))

    if embed_cfg.get("image"):
        embed.set_image(url=parse_placeholders(embed_cfg.get("image", ""), member, guild))

    for field in embed_cfg.get("fields", []):
        embed.add_field(
            name=parse_placeholders(field.get("name", "\u200b"), member, guild),
            value=parse_placeholders(field.get("value", "\u200b"), member, guild),
            inline=field.get("inline", False),
        )

    return embed
