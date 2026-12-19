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
            member_names = [member.display_name for member in members]

            games_in_common, counts = await self.steam_api.get_games_in_common(user_ids)
            response = f"""
### Users
{", ".join(member_names)}

### Games
{", ".join(games_in_common) if len(games_in_common) != 0 else "None!"}
"""
            # Max description length is 4096, truncate if there's more games than that
            if len(response) > 4096:
                response = response[:4093] + "..."

            results_embed = discord.Embed(title="Games in Common", description=response, color=discord.Color.blurple())

            if all(value == 0 for value in counts.values()):
                results_embed.set_footer(
                    text="There was probably an issue with the steam API as nobody has any games!"
                )
            else:
                empty_users = []
                for user_id, name in zip(user_ids, member_names):
                    if counts[user_id] == 0:
                        empty_users.append(name)

                if len(empty_users) != 0:
                    results_embed.set_footer(
                        text=f"{', '.join(empty_users)} has no games, there probably was an issue! Try adding the mapping"
                    )

            await interaction.response.edit_message(embed=results_embed)
            self.stop()

    @app_commands.command(description="Returns the games in common for the selected discord users")
    async def get_games_in_common(self, interaction: discord.Interaction):
        await interaction.response.send_message("Select users to compare:", view=self.UserSelectView(self.steam_api))


async def setup(bot):
    steam_api_key = os.getenv("steam_api_key")
    if not steam_api_key:
        logger.warning("Steam API key not found in environment variables.")
        steam_api_key = ""

    steam_api = SteamAPI(steam_api_key, "./steam_mappings.json")
    await bot.add_cog(SteamCog(bot, steam_api))
