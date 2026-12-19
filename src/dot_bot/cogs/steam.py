import logging
import os

import discord
from discord import app_commands
from discord.ext import commands

from dot_bot.services.steam_api import SteamAPI

logger = logging.getLogger(__name__)


class SteamCog(commands.Cog):
    def __init__(self, bot: commands.Bot, steam_api: SteamAPI):
        super().__init__()
        self.bot = bot
        self.steam_api = steam_api

    @app_commands.command(description="Update steamid mapping for a given user")
    async def update_steam_mapping(self, interaction: discord.Interaction, discord_user: discord.Member, steam_id: str):
        await self.steam_api.set_discord_to_steam_id_mapping(discord_user.id, int(steam_id))
        await interaction.response.send_message("Done!", ephemeral=True)

    class UserSelectView(discord.ui.View):
        def __init__(self, steam_api: SteamAPI):
            super().__init__()
            self.steam_api = steam_api

        @discord.ui.select(cls=discord.ui.UserSelect, placeholder="Choose member(s)...", min_values=2, max_values=10)
        async def select_users(self, interaction: discord.Interaction, select: discord.ui.UserSelect):
            members = select.values
            user_ids = [member.id for member in members]
            games_in_common, counts = await self.steam_api.get_games_in_common(user_ids)
            response = f"Games in common : {', '.join(games_in_common) if len(games_in_common) != 0 else 'None!'}"
            if all(value == 0 for value in counts.values()):
                response += "\nThere was probably an issue with the steam API as nobody has any games!"
            else:
                for user_id, member in zip(user_ids, members):
                    if counts[user_id] == 0:
                        response += f"\n{member.name} has no games, there probably was an issue! Try adding the mapping"

            if len(response) > 2000:
                response = response[:1997] + "..."
            await interaction.response.send_message(response)

    @app_commands.command(description="Returns the games in common for the selected discord users")
    async def get_games_in_common(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            "Select users to compare:", view=self.UserSelectView(self.steam_api), ephemeral=True
        )


async def setup(bot):
    steam_api_key = os.getenv("steam_api_key")
    if not steam_api_key:
        logger.warning("Steam API key not found in environment variables.")
        steam_api_key = ""

    steam_api = SteamAPI(steam_api_key, "./steam_mappings.json")
    await bot.add_cog(SteamCog(bot, steam_api))
