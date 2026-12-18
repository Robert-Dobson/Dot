import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

from dot_bot.cogs.embeds import EmbedCog


def create_embed_cog(replaced_links, bot_id=123, channel=None):
    class MockLinkProvider:
        def replace_all_links(self, text):
            return replaced_links

    mock_link_providers = [MockLinkProvider()]
    return EmbedCog(SimpleNamespace(user=SimpleNamespace(id=bot_id), get_channel=lambda _: channel), mock_link_providers)


def create_channel(message=None):
    return SimpleNamespace(fetch_message=AsyncMock(return_value=message))


def create_message(content, user_id=50, created_at=discord.utils.utcnow()):
    return SimpleNamespace(
        id=1,
        channel=SimpleNamespace(id=1),
        author=SimpleNamespace(id=user_id),
        content=content,
        edit=AsyncMock(),
        reply=AsyncMock(),
        created_at=created_at,
        delete=AsyncMock(),
    )


def create_reaction_event(emoji_name, message_id):
    return SimpleNamespace(
        emoji=SimpleNamespace(name=emoji_name),
        channel_id=1,
        message_id=message_id,
    )


async def test_embed_cog_replaces_links():
    cog = create_embed_cog(replaced_links=["https://example.com/replaced_link"])
    message = create_message("Check this link: https://example.com/original_link")

    # Call the on_message listener
    await cog.on_message(message)

    # Check that the embed was suppressed and the reply was sent with the replaced link
    message.edit.assert_awaited_once_with(suppress=True)
    message.reply.assert_awaited_once_with(
        content="https://example.com/replaced_link\n-# If I got this wrong, react with ❌ within 5 minutes to delete this message."
    )


async def test_embed_cog_ignores_bot_messages():
    cog = create_embed_cog(replaced_links=["https://example.com/replaced_link"], bot_id=123)
    message = create_message("Check this link: https://example.com/original_link", user_id=123)

    # Call the on_message listener
    await cog.on_message(message)

    # Check that neither edit nor reply was called since the message is from the bot itself
    message.edit.assert_not_awaited()
    message.reply.assert_not_awaited()


async def test_embed_cog_no_links():
    cog = create_embed_cog(replaced_links=[])
    message = create_message("This message has no links.")

    # Call the on_message listener
    await cog.on_message(message)

    # Check that neither edit nor reply was called since there are no links to replace
    message.edit.assert_not_awaited()
    message.reply.assert_not_awaited()


async def test_embed_cog_reaction_deletes_message():
    message = create_message("This is a bot message.", user_id=123)
    channel = create_channel(message=message)
    cog = create_embed_cog(replaced_links=[], bot_id=123, channel=channel)

    # Simulate a reaction event with ❌ emoji
    reaction_event = create_reaction_event(emoji_name="❌", message_id=1)

    # Call the on_raw_reaction_add listener
    await cog.on_raw_reaction_add(reaction_event)

    # Check that the message was deleted
    message.delete.assert_awaited_once()


async def test_embed_cog_reaction_ignores_old_message():
    old_message_time = discord.utils.utcnow() - datetime.timedelta(minutes=6)
    message = create_message("This is an old bot message.", user_id=123, created_at=old_message_time)
    channel = create_channel(message=message)
    cog = create_embed_cog(replaced_links=[], bot_id=123, channel=channel)

    # Simulate a reaction event with ❌ emoji
    reaction_event = create_reaction_event(emoji_name="❌", message_id=1)

    # Call the on_raw_reaction_add listener
    await cog.on_raw_reaction_add(reaction_event)

    # Check that the message was not deleted since it's older than 5 minutes
    message.delete.assert_not_awaited()


async def test_embed_cog_reaction_ignores_non_bot_message():
    message = create_message("This is a user message.", user_id=456)
    channel = create_channel(message=message)
    cog = create_embed_cog(replaced_links=[], bot_id=123, channel=channel)

    # Simulate a reaction event with ❌ emoji
    reaction_event = create_reaction_event(emoji_name="❌", message_id=1)

    # Call the on_raw_reaction_add listener
    await cog.on_raw_reaction_add(reaction_event)

    # Check that the message was not deleted since it's not from the bot
    message.delete.assert_not_awaited()


async def test_embed_cog_reaction_ignores_non_x_emoji():
    message = create_message("This is a bot message.", user_id=123)
    channel = create_channel(message=message)
    cog = create_embed_cog(replaced_links=[], bot_id=123, channel=channel)

    # Simulate a reaction event with a different emoji
    reaction_event = create_reaction_event(emoji_name="👍", message_id=1)

    # Call the on_raw_reaction_add listener
    await cog.on_raw_reaction_add(reaction_event)

    # Check that the message was not deleted since the emoji is not ❌
    message.delete.assert_not_awaited()
