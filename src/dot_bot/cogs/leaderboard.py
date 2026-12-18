import logging

from discord import Interaction, Message, app_commands
from discord.ext import commands, tasks

from dot_bot.services.leaderboard_db import LeaderboardDB

logger = logging.getLogger(__name__)


class LeaderboardCog(commands.Cog):
    def __init__(self, bot: commands.Bot, leaderboard: LeaderboardDB):
        super().__init__()
        self.bot = bot
        self.leaderboard_data = leaderboard

    async def cog_load(self):
        self.save_leaderboard.start()

    def cog_unload(self):
        self.save_leaderboard.cancel()
        if self.bot.loop.is_running():
            logger.info("Saving leaderboard (unscheduled) ...")
            self.bot.loop.create_task(self.leaderboard_data.save_leaderboard())

    @tasks.loop(minutes=5)
    async def save_leaderboard(self):
        """Periodically save the leaderboard to the JSON file so it can be recovered on crash."""
        logger.info("Saving leaderboard (scheduled) ...")
        await self.leaderboard_data.save_leaderboard()

    @commands.Cog.listener()
    async def on_message(self, message: Message):
        """Listener that increments the message count for a user in the leaderboard whenever they send a message."""
        if message.author == self.bot.user:
            return

        guild_id = str(message.guild.id)
        user_id = str(message.author.id)

        await self.leaderboard_data.increment_score(guild_id, user_id)

    @app_commands.command(description="Display the leaderboard for the current guild")
    async def leaderboard(self, interaction: Interaction):
        """Command to display the leaderboard for the current guild."""
        await interaction.response.defer()
        guild_id = str(interaction.guild.id)

        leaderboard = await self.leaderboard_data.get_leaderboard(guild_id)
        if not leaderboard:
            await interaction.followup.send("No messages have been recorded for this server yet.")
            return

        leaderboard_message = "Leaderboard:\n"
        leaderboard_with_usernames = [
            (user.display_name, message_count)
            for user_id, message_count in leaderboard
            if (user := interaction.guild.get_member(int(user_id)))
        ]
        for i, (username, message_count) in enumerate(leaderboard_with_usernames):
            leaderboard_message += f"{i + 1}. {username}: {message_count} messages\n"

        await interaction.followup.send(leaderboard_message)


async def setup(bot):
    leaderboard = await LeaderboardDB.create()
    cog = LeaderboardCog(bot, leaderboard)
    await bot.add_cog(cog)
