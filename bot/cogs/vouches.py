import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, func
from database.connection import AsyncSessionLocal
from database.models import Vouch


class Vouches(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="vouch", description="Vouche fur einen Nutzer")
    async def vouch(self, interaction: discord.Interaction, member: discord.Member, comment: str = None):
        if member.id == interaction.user.id:
            await interaction.response.send_message("Du kannst dir nicht selbst vouchen.", ephemeral=True)
            return
        if member.bot:
            await interaction.response.send_message("Bots konnen keine Vouches erhalten.", ephemeral=True)
            return

        async with AsyncSessionLocal() as session:
            session.add(Vouch(
                guild_id=interaction.guild.id,
                vouched_user_id=member.id,
                voucher_id=interaction.user.id,
                comment=comment,
            ))
            await session.commit()

        embed = discord.Embed(
            title="Vouch erteilt",
            description=f"{interaction.user.mention} hat {member.mention} gevoucht!" + (f"\n**Kommentar:** {comment}" if comment else ""),
            color=discord.Color.green(),
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="vouches", description="Zeigt die Vouches eines Nutzers")
    async def vouches(self, interaction: discord.Interaction, member: discord.Member = None):
        target = member or interaction.user
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Vouch).where(Vouch.guild_id == interaction.guild.id, Vouch.vouched_user_id == target.id)
                .order_by(Vouch.created_at.desc()).limit(20)
            )
            vouches = result.scalars().all()

        count_result = await self._count_vouches(interaction.guild.id, target.id)
        embed = discord.Embed(
            title=f"Vouches: {target.display_name}",
            description=f"Gesamt: **{count_result}** Vouches",
            color=discord.Color(0x5865F2),
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        for v in vouches[:10]:
            embed.add_field(
                name=f"Von <@{v.voucher_id}> — {v.created_at.strftime('%d.%m.%Y')}",
                value=v.comment or "Kein Kommentar",
                inline=False,
            )
        await interaction.response.send_message(embed=embed)

    async def _count_vouches(self, guild_id: int, user_id: int) -> int:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(func.count()).where(Vouch.guild_id == guild_id, Vouch.vouched_user_id == user_id)
            )
            return result.scalar() or 0


async def setup(bot):
    await bot.add_cog(Vouches(bot))
