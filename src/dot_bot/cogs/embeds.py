import datetime
import logging

import discord
from discord.ext import commands

from dot_bot.services.link_fixer import LinkFixer

logger = logging.getLogger(__name__)


class EmbedCog(commands.Cog):
    def __init__(self, bot: commands.Bot, link_providers: list[LinkFixer]):
        super().__init__()
        self.bot = bot
        self.link_providers = link_providers

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """
        Process incoming messages and replace links with alternative versions.
        """
        if message.author == self.bot.user:
            return

        # Get all replaced links from the message contents, configured by the link providers
        replaced_links = []
        for provider in self.link_providers:
            replaced_links.extend(provider.replace_all_links(message.content))

        if not replaced_links:
            return

        # Delete embeds on the original message
        try:
            await message.edit(suppress=True)
        except discord.Forbidden:
            logger.warning(
                f"Failed to suppress embeds for message {message.id} in channel {message.channel.id} due to insufficient permissions."
            )

        links = "\n".join(replaced_links)
        content = f"{links}\n-# If I got this wrong, react with ❌ within 5 minutes to delete this message."
        logger.info(f"Replying to message {message.id} in channel {message.channel.id} with replaced links.")
        await message.reply(content=content)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, reactionEvent: discord.RawReactionActionEvent):
        """
        Delete the bot's message if a user reacts with ❌ within 5 minutes of the message being sent.
        """
        if reactionEvent.emoji.name != "❌":
            return

        channel = self.bot.get_channel(reactionEvent.channel_id)
        if channel is None:
            return

        try:
            message = await channel.fetch_message(reactionEvent.message_id)

            if message.created_at < (discord.utils.utcnow() - datetime.timedelta(minutes=5)):
                logger.info(
                    f"Reaction ❌ on message {reactionEvent.message_id} in channel {reactionEvent.channel_id} ignored due to time limit."
                )
                return

            if message.author == self.bot.user:
                logger.info(
                    f"Deleting message {reactionEvent.message_id} in channel {reactionEvent.channel_id} due to ❌ reaction."
                )
                await message.delete()
        except discord.Forbidden:
            logger.warning(
                f"Failed to delete message {reactionEvent.message_id} in channel {reactionEvent.channel_id} due to insufficient permissions.",
            )


async def setup(bot):
    # https://github.com/Kyrela/FixTweetBot/blob/main/README.md#awesome-fixers
    link_providers = [
        LinkFixer(
            name="Reddit",
            original_domain="reddit.com",
            replacement_domains=["vxreddit.com", "rxddit.com", "redditez.com"],
        ),
        LinkFixer(
            name="Instagram",
            original_domain="instagram.com",
            replacement_domains=["oginstagram.com", "uuinstagram.com", "zzinstagram.com", "kkinstagram.com"],
        ),
        LinkFixer(name="Twitter", original_domain="twitter.com", replacement_domains=["fxtwitter.com", "vxtwitter.com"]),
        LinkFixer(name="x", original_domain="x.com", replacement_domains=["fixupx.com", "fixvx.com"]),
        LinkFixer(name="Spotify", original_domain="spotify.com", replacement_domains=["fixspotify.com", "fixspotify.com"]),
    ]
    await bot.add_cog(EmbedCog(bot, link_providers))
