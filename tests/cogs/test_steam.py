from types import SimpleNamespace
from unittest.mock import AsyncMock

from dot_bot.cogs.steam import SteamCog


class MockSteamAPI:
    def __init__(self, games=None, counts=None):
        self.mapping_calls = []
        self.games = games if games else set()
        self.counts = counts if counts else {}

    async def set_discord_to_steam_id_mapping(self, discord_id, steam_id):
        self.mapping_calls.append((discord_id, steam_id))

    async def get_games_in_common(self, user_ids):
        self.user_ids = user_ids
        return self.games, self.counts


def create_cog(steam_api):
    return SteamCog(SimpleNamespace(), steam_api)


async def test_update_steam_mapping():
    steam_api = MockSteamAPI()
    cog = create_cog(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))

    await cog.update_steam_mapping.callback(cog, interaction, SimpleNamespace(id=123), "456")

    assert steam_api.mapping_calls == [(123, 456)]
    interaction.response.send_message.assert_awaited_once_with("Done!", ephemeral=True)


async def test_get_games_in_common_opens_user_select():
    steam_api = MockSteamAPI()
    cog = create_cog(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(send_message=AsyncMock()))

    await cog.get_games_in_common.callback(cog, interaction)

    interaction.response.send_message.assert_awaited_once()
    args, kwargs = interaction.response.send_message.await_args
    assert args == ("Select users to compare:",)
    assert isinstance(kwargs["view"], SteamCog.UserSelectView)


async def test_select_users_reports_games_in_common():
    steam_api = MockSteamAPI(games={"Outer Wilds"}, counts={123: 4, 456: 3})
    view = SteamCog.UserSelectView(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(edit_message=AsyncMock()))
    members = [SimpleNamespace(id=123, nick="Alice"), SimpleNamespace(id=456, nick="Bob")]
    view.select_users._values = members

    await view.select_users.callback(interaction)

    assert steam_api.user_ids == [123, 456]
    embed = interaction.response.edit_message.await_args.kwargs["embed"]
    assert interaction.response.edit_message.await_args.kwargs["view"] is None
    assert embed.title == "Games in Common"
    assert [(field.name, field.value, field.inline) for field in embed.fields] == [
        ("Users:", "Alice, Bob", False),
        ("Games:", "Outer Wilds", False),
    ]


async def test_select_users_warns_when_no_games_are_found():
    steam_api = MockSteamAPI(games=set(), counts={123: 0, 456: 0})
    view = SteamCog.UserSelectView(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(edit_message=AsyncMock()))
    members = [SimpleNamespace(id=123, nick="Alice"), SimpleNamespace(id=456, nick="Bob")]
    view.select_users._values = members

    await view.select_users.callback(interaction)

    embed = interaction.response.edit_message.await_args.kwargs["embed"]
    fields = {field.name: field.value for field in embed.fields}
    assert fields["Games:"] == "None!"
    assert "nobody has any games!" in fields["WARNING:"]


async def test_select_users_warns_when_one_user_has_no_games():
    steam_api = MockSteamAPI(games={"Outer Wilds"}, counts={123: 4, 456: 0})
    view = SteamCog.UserSelectView(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(edit_message=AsyncMock()))
    members = [SimpleNamespace(id=123, nick="Alice"), SimpleNamespace(id=456, nick="Bob")]
    view.select_users._values = members

    await view.select_users.callback(interaction)

    embed = interaction.response.edit_message.await_args.kwargs["embed"]
    fields = {field.name: field.value for field in embed.fields}
    assert fields["Games:"] == "Outer Wilds"
    assert "Bob has no games" in fields["WARNING:"]


async def test_select_users_handles_long_game_lists():
    games = {f"Game {i:03d} " + "x" * 30 for i in range(100)}
    steam_api = MockSteamAPI(games=games, counts={123: 4})
    view = SteamCog.UserSelectView(steam_api)
    interaction = SimpleNamespace(response=SimpleNamespace(edit_message=AsyncMock()))
    view.select_users._values = [SimpleNamespace(id=123, nick="Alice")]

    await view.select_users.callback(interaction)

    embed = interaction.response.edit_message.await_args.kwargs["embed"]
    fields = {field.name: field.value for field in embed.fields}
    assert fields["Users:"] == "Alice"
    assert "Game " in fields["Games:"]
