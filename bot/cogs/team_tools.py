import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select, delete
from database.connection import AsyncSessionLocal
from database.models import TeamEntry


class TeamTools(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    team_group = app_commands.Group(name="team", description="Team-Verwaltung")

    @team_group.command(name="add", description="Mitglied zum Team hinzufugen")
    @app_commands.default_permissions(administrator=True)
    async def team_add(self, interaction: discord.Interaction, member: discord.Member, role_label: str, note: str = None):
        async with AsyncSessionLocal() as session:
            session.add(TeamEntry(guild_id=interaction.guild.id, user_id=member.id, role_label=role_label, note=note))
            await session.commit()
        await interaction.response.send_message(f"{member.mention} als **{role_label}** zum Team hinzugefugt.", ephemeral=True)

    @team_group.command(name="remove", description="Mitglied aus dem Team entfernen")
    @app_commands.default_permissions(administrator=True)
    async def team_remove(self, interaction: discord.Interaction, member: discord.Member):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(TeamEntry).where(TeamEntry.guild_id == interaction.guild.id, TeamEntry.user_id == member.id))
            await session.commit()
        await interaction.response.send_message(f"{member.mention} aus dem Team entfernt.", ephemeral=True)

    @team_group.command(name="list", description="Team anzeigen")
    async def team_list(self, interaction: discord.Interaction):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(TeamEntry).where(TeamEntry.guild_id == interaction.guild.id))
            entries = result.scalars().all()

        if not entries:
            await interaction.response.send_message("Das Team ist leer.", ephemeral=True)
            return

        embed = discord.Embed(title=f"Team — {interaction.guild.name}", color=discord.Color(0x5865F2))
        by_role: dict[str, list] = {}
        for e in entries:
            by_role.setdefault(e.role_label, []).append(e)

        for role_label, members in by_role.items():
            value = "\n".join(
                f"<@{m.user_id}>" + (f" — {m.note}" if m.note else "")
                for m in members
            )
            embed.add_field(name=f"**{role_label}**", value=value, inline=False)

        await interaction.response.send_message(embed=embed)

    @team_group.command(name="post", description="Team-Liste in einen Kanal senden")
    @app_commands.default_permissions(administrator=True)
    async def team_post(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        ch = channel or interaction.channel
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(TeamEntry).where(TeamEntry.guild_id == interaction.guild.id))
            entries = result.scalars().all()

        if not entries:
            await interaction.response.send_message("Das Team ist leer.", ephemeral=True)
            return

        embed = discord.Embed(title=f"Unser Team", color=discord.Color(0x5865F2))
        embed.set_author(name=interaction.guild.name, icon_url=interaction.guild.icon.url if interaction.guild.icon else None)

        by_role: dict[str, list] = {}
        for e in entries:
            by_role.setdefault(e.role_label, []).append(e)

        for role_label, members in by_role.items():
            value = "\n".join(
                f"<@{m.user_id}>" + (f" — {m.note}" if m.note else "")
                for m in members
            )
            embed.add_field(name=f"__**{role_label}**__", value=value, inline=False)

        await ch.send(embed=embed)
        await interaction.response.send_message(f"Team-Liste in {ch.mention} gesendet.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(TeamTools(bot))
