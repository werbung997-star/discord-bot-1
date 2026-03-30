import discord
from discord.ext import commands
from collections import defaultdict
import time
import re
from bot.utils.helpers import get_guild_settings


INVITE_PATTERN = re.compile(r"discord(?:\.gg|app\.com/invite|\.com/invite)/[a-zA-Z0-9\-]+")
LINK_PATTERN = re.compile(r"https?://\S+")


class AutoMod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._spam_tracker: dict[int, dict[int, list]] = defaultdict(lambda: defaultdict(list))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if message.author.guild_permissions.manage_messages:
            return

        settings = await get_guild_settings(message.guild.id)

        # Anti-Spam
        if settings.antispam_enabled:
            await self._check_spam(message, settings)

        # Anti-Ad
        if settings.antiad_enabled or settings.blacklisted_words or settings.blocked_links:
            await self._check_ad(message, settings)

    async def _check_spam(self, message: discord.Message, settings):
        guild_id = message.guild.id
        user_id = message.author.id
        threshold = settings.antispam_threshold or 5
        interval = settings.antispam_interval or 5

        now = time.time()
        msgs = self._spam_tracker[guild_id][user_id]
        msgs.append(now)
        self._spam_tracker[guild_id][user_id] = [t for t in msgs if now - t < interval]

        if len(self._spam_tracker[guild_id][user_id]) >= threshold:
            self._spam_tracker[guild_id][user_id] = []
            try:
                await message.delete()
            except Exception:
                pass

            def check(m):
                return m.author == message.author and m.channel == message.channel

            try:
                await message.channel.purge(limit=10, check=check)
            except Exception:
                pass

            try:
                await message.author.send(
                    embed=discord.Embed(
                        title="Anti-Spam",
                        description=f"Du wurdest auf **{message.guild.name}** wegen Spam verwarnt.",
                        color=discord.Color.red(),
                    )
                )
            except Exception:
                pass

            warn_channel = message.channel
            embed = discord.Embed(
                title="Anti-Spam ausgelost",
                description=f"{message.author.mention} hat zu viele Nachrichten gesendet.",
                color=discord.Color.orange(),
            )
            await warn_channel.send(embed=embed, delete_after=5)

    async def _check_ad(self, message: discord.Message, settings):
        whitelist = settings.antiad_whitelist or []
        bypass_roles = [int(r) for r in (settings.automod_bypass_roles or []) if str(r).isdigit()]

        if bypass_roles:
            user_role_ids = [role.id for role in message.author.roles]
            if any(rid in user_role_ids for rid in bypass_roles):
                return

        has_invite = bool(INVITE_PATTERN.search(message.content))
        blocked_links = [lnk.lower() for lnk in (settings.blocked_links or [])]
        has_blocked_link = any(lnk in message.content.lower() for lnk in blocked_links) if blocked_links else False
        has_link = bool(LINK_PATTERN.search(message.content))

        blacklisted = [w.lower() for w in (settings.blacklisted_words or [])]
        has_blacklisted = any(w in message.content.lower() for w in blacklisted) if blacklisted else False

        delete_msg = has_invite or has_blocked_link or has_blacklisted

        if not delete_msg:
            return

        if str(message.author.id) in [str(w) for w in whitelist]:
            return

        if message.author.guild_permissions.manage_messages:
            return

        try:
            await message.delete()
        except Exception:
            pass

        reason = "Eingeladener Link" if has_invite else ("Blockierter Link" if has_blocked_link else "Verbotenes Wort")
        try:
            await message.author.send(
                embed=discord.Embed(
                    title="Auto-Moderation",
                    description=f"Deine Nachricht auf **{message.guild.name}** wurde gelöscht.\nGrund: {reason}",
                    color=discord.Color.red(),
                )
            )
        except Exception:
            pass

        if settings.automod_log_channel:
            ch = message.guild.get_channel(settings.automod_log_channel)
            if ch:
                log_embed = discord.Embed(
                    title="AutoMod: Nachricht gelöscht",
                    description=f"**Nutzer:** {message.author.mention}\n**Kanal:** {message.channel.mention}\n**Grund:** {reason}\n**Inhalt:** {message.content[:200]}",
                    color=discord.Color.orange()
                )
                try:
                    await ch.send(embed=log_embed)
                except Exception:
                    pass


async def setup(bot):
    await bot.add_cog(AutoMod(bot))
