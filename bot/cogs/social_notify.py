import discord
from discord.ext import commands, tasks
from discord import app_commands
from sqlalchemy import select
from database.connection import AsyncSessionLocal
from database.models import SocialSubscription
import aiohttp
import feedparser
from bot.config import YOUTUBE_API_KEY, TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET
import asyncio


class SocialNotify(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._twitch_token: str = ""
        self.check_youtube.start()
        self.check_twitch.start()

    def cog_unload(self):
        self.check_youtube.cancel()
        self.check_twitch.cancel()

    async def _get_subscriptions(self, platform: str) -> list[SocialSubscription]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(SocialSubscription).where(
                    SocialSubscription.platform == platform,
                    SocialSubscription.enabled == True,
                )
            )
            return result.scalars().all()

    async def _update_last_post(self, sub_id: int, post_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SocialSubscription).where(SocialSubscription.id == sub_id))
            sub = result.scalar_one_or_none()
            if sub:
                sub.last_post_id = post_id
                await session.commit()

    # ── YouTube ───────────────────────────────────────────────────────────────
    @tasks.loop(minutes=10)
    async def check_youtube(self):
        if not YOUTUBE_API_KEY:
            return
        subs = await self._get_subscriptions("youtube")
        async with aiohttp.ClientSession() as http:
            for sub in subs:
                try:
                    url = f"https://www.googleapis.com/youtube/v3/search?key={YOUTUBE_API_KEY}&channelId={sub.handle}&part=snippet&order=date&maxResults=1&type=video"
                    async with http.get(url) as resp:
                        data = await resp.json()
                    items = data.get("items", [])
                    if not items:
                        continue
                    item = items[0]
                    video_id = item["id"]["videoId"]
                    if sub.last_post_id == video_id:
                        continue
                    await self._update_last_post(sub.id, video_id)
                    title = item["snippet"]["title"]
                    channel_name = item["snippet"]["channelTitle"]
                    url_yt = f"https://youtube.com/watch?v={video_id}"
                    await self._send_notification(sub, f"**{channel_name}** hat ein neues Video veroffentlicht!\n**{title}**\n{url_yt}", "YouTube")
                except Exception:
                    pass

    # ── Twitch ────────────────────────────────────────────────────────────────
    @tasks.loop(minutes=5)
    async def check_twitch(self):
        if not TWITCH_CLIENT_ID or not TWITCH_CLIENT_SECRET:
            return
        subs = await self._get_subscriptions("twitch")
        if not subs:
            return
        if not self._twitch_token:
            await self._refresh_twitch_token()
        async with aiohttp.ClientSession() as http:
            for sub in subs:
                try:
                    headers = {"Client-ID": TWITCH_CLIENT_ID, "Authorization": f"Bearer {self._twitch_token}"}
                    async with http.get(f"https://api.twitch.tv/helix/streams?user_login={sub.handle}", headers=headers) as resp:
                        data = await resp.json()
                    stream = data.get("data", [None])[0]
                    if not stream:
                        continue
                    stream_id = stream["id"]
                    if sub.last_post_id == stream_id:
                        continue
                    await self._update_last_post(sub.id, stream_id)
                    title = stream["title"]
                    game = stream.get("game_name", "")
                    url_tw = f"https://twitch.tv/{sub.handle}"
                    await self._send_notification(sub, f"**{sub.handle}** ist jetzt live auf Twitch!\n**{title}**" + (f"\nSpielt: {game}" if game else "") + f"\n{url_tw}", "Twitch")
                except Exception:
                    pass

    async def _refresh_twitch_token(self):
        async with aiohttp.ClientSession() as http:
            async with http.post(
                "https://id.twitch.tv/oauth2/token",
                data={"client_id": TWITCH_CLIENT_ID, "client_secret": TWITCH_CLIENT_SECRET, "grant_type": "client_credentials"},
            ) as resp:
                data = await resp.json()
                self._twitch_token = data.get("access_token", "")

    async def _send_notification(self, sub: SocialSubscription, content: str, platform: str):
        guild = self.bot.get_guild(sub.guild_id)
        if not guild:
            return
        channel = guild.get_channel(sub.channel_id)
        if not channel:
            return
        mention = f"<@&{sub.mention_role_id}> " if sub.mention_role_id else ""
        color_map = {"YouTube": 0xFF0000, "Twitch": 0x9146FF, "Instagram": 0xE1306C, "TikTok": 0x010101, "Kick": 0x53FC18}
        embed = discord.Embed(description=content, color=discord.Color(color_map.get(platform, 0x5865F2)))
        embed.set_footer(text=platform)
        await channel.send(content=mention, embed=embed)

    # ── Slash Commands ────────────────────────────────────────────────────────
    social_group = app_commands.Group(name="social", description="Social-Media-Benachrichtigungen")

    @social_group.command(name="add", description="Social-Media-Kanal hinzufugen")
    @app_commands.default_permissions(manage_guild=True)
    async def social_add(self, interaction: discord.Interaction,
                          platform: str, handle: str,
                          channel: discord.TextChannel,
                          mention_role: discord.Role = None):
        platform = platform.lower()
        if platform not in ["youtube", "twitch", "instagram", "tiktok", "kick"]:
            await interaction.response.send_message("Ungultige Plattform.", ephemeral=True)
            return
        async with AsyncSessionLocal() as session:
            session.add(SocialSubscription(
                guild_id=interaction.guild.id,
                platform=platform,
                handle=handle,
                channel_id=channel.id,
                mention_role_id=mention_role.id if mention_role else None,
            ))
            await session.commit()
        await interaction.response.send_message(f"**{platform.capitalize()}** `{handle}` → {channel.mention} hinzugefugt.", ephemeral=True)

    @social_group.command(name="list", description="Alle Abonnements anzeigen")
    @app_commands.default_permissions(manage_guild=True)
    async def social_list(self, interaction: discord.Interaction):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(SocialSubscription).where(SocialSubscription.guild_id == interaction.guild.id))
            subs = result.scalars().all()
        if not subs:
            await interaction.response.send_message("Keine Abonnements.", ephemeral=True)
            return
        embed = discord.Embed(title="Social-Media Abonnements", color=discord.Color(0x5865F2))
        for s in subs:
            embed.add_field(name=f"{s.platform.capitalize()} — {s.handle}", value=f"Kanal: <#{s.channel_id}>", inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(SocialNotify(bot))
