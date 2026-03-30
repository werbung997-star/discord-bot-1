import discord
from discord.ext import commands
from discord import app_commands
from sqlalchemy import select
from database.connection import AsyncSessionLocal
from database.models import Poll


EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]


class Polls(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="poll", description="Erstellt eine Umfrage (max. 5 Optionen)")
    async def poll(self, interaction: discord.Interaction, question: str,
                   option1: str, option2: str,
                   option3: str = None, option4: str = None, option5: str = None):
        options = [o for o in [option1, option2, option3, option4, option5] if o]

        embed = discord.Embed(title=question, color=discord.Color(0x5865F2))
        desc = "\n".join(f"{EMOJIS[i]} {opt}" for i, opt in enumerate(options))
        embed.description = desc
        embed.set_footer(text=f"Umfrage von {interaction.user.display_name}")

        await interaction.response.send_message("Umfrage wird erstellt...", ephemeral=True)
        msg = await interaction.channel.send(embed=embed)

        for i in range(len(options)):
            await msg.add_reaction(EMOJIS[i])

        async with AsyncSessionLocal() as session:
            poll = Poll(
                guild_id=interaction.guild.id,
                channel_id=interaction.channel.id,
                message_id=msg.id,
                question=question,
                options=options,
                votes={},
            )
            session.add(poll)
            await session.commit()

    @app_commands.command(name="pollresults", description="Zeigt Ergebnisse einer Umfrage")
    async def pollresults(self, interaction: discord.Interaction, message_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Poll).where(Poll.message_id == int(message_id)))
            poll = result.scalar_one_or_none()

        if not poll:
            await interaction.response.send_message("Umfrage nicht gefunden.", ephemeral=True)
            return

        try:
            msg = await interaction.channel.fetch_message(int(message_id))
        except Exception:
            await interaction.response.send_message("Nachricht nicht gefunden.", ephemeral=True)
            return

        embed = discord.Embed(title=f"Ergebnisse: {poll.question}", color=discord.Color.gold())
        for i, opt in enumerate(poll.options):
            reaction = discord.utils.get(msg.reactions, emoji=EMOJIS[i])
            count = (reaction.count - 1) if reaction else 0
            embed.add_field(name=f"{EMOJIS[i]} {opt}", value=f"{count} Stimme(n)", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="pollclose", description="Schliesst eine Umfrage")
    @app_commands.default_permissions(manage_messages=True)
    async def pollclose(self, interaction: discord.Interaction, message_id: str):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Poll).where(Poll.message_id == int(message_id)))
            poll = result.scalar_one_or_none()
            if poll:
                poll.active = False
                await session.commit()
        await interaction.response.send_message("Umfrage geschlossen.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Polls(bot))
