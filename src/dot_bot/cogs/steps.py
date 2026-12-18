from io import BytesIO

import discord
import pandas as pd
from discord import app_commands
from discord.ext import commands

from dot_bot.services.step_processor import StepProcessor


class StepCog(commands.Cog):
    def __init__(self, bot):
        super().__init__()
        self.bot = bot

    @app_commands.command(description="Generates a Stepup report using a given csv")
    async def step_report(self, interaction: discord.Interaction, csv: discord.Attachment):
        if not csv.filename.endswith(".csv"):
            await interaction.response.send_message("Not a csv file")
            return

        try:
            bytes = await csv.read()
            df = pd.read_csv(BytesIO(bytes), na_values=["N.A"])
            step_processor = StepProcessor(df)
            summary = step_processor.get_report()
            await interaction.response.send_message(summary)
        except Exception as e:
            await interaction.response.send_message(f"Invalid csv file: {e}")


async def setup(bot):
    await bot.add_cog(StepCog(bot))
