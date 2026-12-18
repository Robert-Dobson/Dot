from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from dot_bot.cogs.leaderboard import LeaderboardCog


@pytest.fixture
def mock_leaderboard():
    class MockLeaderboard:
        def __init__(self):
            self.calls = []

        async def increment_score(self, guild_id, user_id):
            self.calls.append((guild_id, user_id))

        async def get_leaderboard(self, guild_id):
            return [["123", 5], ["456", 3], ["789", 1]]

        async def save_leaderboard(self):
            self.calls.append("save_leaderboard")

    return MockLeaderboard()


def create_cog(mock_leaderboard):
    return LeaderboardCog(SimpleNamespace(user=None), mock_leaderboard)


async def test_on_message_increments_score(mock_leaderboard):
    cog = create_cog(mock_leaderboard)
    message = SimpleNamespace(author=SimpleNamespace(id=123), guild=SimpleNamespace(id=456))

    await cog.on_message(message)

    assert ("456", "123") in mock_leaderboard.calls


async def test_on_message_ignores_bot_messages(mock_leaderboard):
    cog = create_cog(mock_leaderboard)
    message = SimpleNamespace(author=SimpleNamespace(id=123), guild=SimpleNamespace(id=456))
    cog.bot.user = SimpleNamespace(id=123)  # Simulate bot's own user ID

    await cog.on_message(message)

    assert ("456", "123") not in mock_leaderboard.calls


async def test_leaderboard_command(mock_leaderboard):
    cog = create_cog(mock_leaderboard)
    interaction = SimpleNamespace(
        guild=SimpleNamespace(id=456, get_member=lambda user_id: SimpleNamespace(display_name=f"User {user_id}")),
        response=SimpleNamespace(defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )

    await cog.leaderboard.callback(cog, interaction)

    expected_message = "Leaderboard:\n1. User 123: 5 messages\n2. User 456: 3 messages\n3. User 789: 1 messages\n"
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once_with(expected_message)


async def test_leaderboard_command_leaves_out_those_not_in_guild(mock_leaderboard):
    cog = create_cog(mock_leaderboard)
    interaction = SimpleNamespace(
        guild=SimpleNamespace(
            id=456, get_member=lambda user_id: SimpleNamespace(display_name=f"User {user_id}") if user_id != 456 else None
        ),
        response=SimpleNamespace(defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
    )

    await cog.leaderboard.callback(cog, interaction)

    expected_message = "Leaderboard:\n1. User 123: 5 messages\n2. User 789: 1 messages\n"
    interaction.response.defer.assert_awaited_once()
    interaction.followup.send.assert_awaited_once_with(expected_message)
