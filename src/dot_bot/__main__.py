import asyncio
import logging
import os
import signal
from logging.handlers import RotatingFileHandler

import discord
from discord.ext import commands
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

COGS = (
    "dot_bot.cogs.embeds",
    "dot_bot.cogs.leaderboard",
    "dot_bot.cogs.misc",
    # "dot_bot.cogs.music",  # Disabled as yt-dlp does not work
    "dot_bot.cogs.steps",
    "dot_bot.cogs.steam",
)


class DotBot(commands.Bot):
    async def setup_hook(self) -> None:
        for cog in COGS:
            await self.load_extension(cog)
            logger.info(f"Loaded cog: {cog}")

    async def close(self) -> None:
        if leaderboard := self.get_cog("LeaderboardCog"):
            try:
                await leaderboard.save_leaderboard()
            except Exception:
                logger.exception("Failed to flush leaderboard during shutdown")

        await super().close()


def setup_logging() -> None:
    handler = RotatingFileHandler(
        filename="dot.log",
        encoding="utf-8",
        mode="a",
        maxBytes=1024 * 1024 * 20,
        backupCount=5,
    )
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(handler)


async def main() -> None:
    setup_logging()
    load_dotenv()

    token = os.getenv("discord_token")
    if not token:
        logger.exception("Discord token not found in environment variables.")
        return

    # Ensure on linux that the bot can be gracefully shut down with SIGINT and SIGTERM signals
    loop = asyncio.get_running_loop()
    main_task = asyncio.current_task()
    if main_task is not None:
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, main_task.cancel)
            except NotImplementedError:
                pass

    try:
        async with DotBot(command_prefix="/", intents=discord.Intents.all()) as bot:
            await bot.start(token)
    except asyncio.CancelledError:
        logger.info("Shutdown signal received.")


if __name__ == "__main__":
    asyncio.run(main())
