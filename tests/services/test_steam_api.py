import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

import dot_bot.services.steam_api as steam_api
from dot_bot.services.steam_api import SteamAPI

GAMES_RESPONSE = {
    "response": {
        "game_count": 4,
        "games": [
            {"appid": 3892270, "name": "Gamble With Your Friends"},
            {"appid": 4069520, "name": "Super Battle Golf"},
            {"appid": 4704690, "name": "MECCHA CHAMELEON"},
            {"appid": 5037200, "name": "just volleyball"},
        ],
    }
}
GAMES = set(["Gamble With Your Friends", "Super Battle Golf", "MECCHA CHAMELEON", "just volleyball"])


@pytest.fixture(autouse=True)
def return_games(monkeypatch):
    def fake_get(url, params, **kwargs):
        # Full game response
        if params["steamid"] == 0:
            data = deepcopy(GAMES_RESPONSE)
        # Partial game response 1
        elif params["steamid"] == 1:
            data = deepcopy(GAMES_RESPONSE)
            data["response"]["game_count"] = 3
            del data["response"]["games"][0]
        # Partial game response 2
        elif params["steamid"] == 2:
            data = deepcopy(GAMES_RESPONSE)
            data["response"]["game_count"] = 3
            del data["response"]["games"][1]
        # No games
        elif params["steamid"] == 3:
            data = deepcopy(GAMES_RESPONSE)
            data["response"]["game_count"] = 0
            data["response"]["games"] = []
        # Fail
        elif params["steamid"] == 4:
            return SimpleNamespace(status_code=404)
        # Invalid response
        elif params["steamid"] == 5:
            return SimpleNamespace(status_code=200, text='{"PANIC":"test"}')
        # Malformed JSON
        elif params["steamid"] == 6:
            return SimpleNamespace(status_code=200, text="{{}")

        return SimpleNamespace(status_code=200, text=json.dumps(data))

    monkeypatch.setattr(steam_api.requests, "get", fake_get)


@pytest.fixture()
async def setup_mapping(tmp_path):
    # Use a temporary file for the leaderboard database during tests
    db_file = tmp_path / "steammapping.json"
    db_file.write_text(json.dumps({"0": 0, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}))

    yield db_file
    # Cleanup after test
    if db_file.exists():
        db_file.unlink()


def test_get_owned_games_returns_games():
    steam = SteamAPI("test", "")
    assert steam.get_owned_games(0) == GAMES


def test_get_owned_games_returns_nothing_if_no_games():
    steam = SteamAPI("test", "")
    assert steam.get_owned_games(3) == set([])


def test_get_owned_games_returns_nothing_if_api_fails():
    steam = SteamAPI("test", "")
    assert steam.get_owned_games(4) == set([])


def test_get_owned_games_returns_nothing_if_invalid_response():
    steam = SteamAPI("test", "")
    assert steam.get_owned_games(5) == set([])


def test_get_owned_games_return_nothing_if_malformed_response():
    steam = SteamAPI("test", "")
    assert steam.get_owned_games(6) == set([])


async def test_get_games_in_common_returns_games_in_common(setup_mapping):
    steam = SteamAPI("test", str(setup_mapping))
    games, counts = await steam.get_games_in_common([0, 1, 2])
    assert games == {"MECCHA CHAMELEON", "just volleyball"}
    assert counts[0] == 4
    assert counts[1] == 3
    assert counts[2] == 3


async def test_get_games_in_common_omits_empty_games(setup_mapping):
    steam = SteamAPI("test", str(setup_mapping))
    games, counts = await steam.get_games_in_common([0, 1, 3])
    assert games == {"Super Battle Golf", "MECCHA CHAMELEON", "just volleyball"}
    assert counts[0] == 4
    assert counts[1] == 3
    assert counts[3] == 0


async def test_set_discord_to_steam_id_mapping_adds_new_mapping(setup_mapping):
    steam = SteamAPI("test", str(setup_mapping))

    await steam.set_discord_to_steam_id_mapping(7, 42)

    mapping = json.loads(setup_mapping.read_text())
    assert mapping["7"] == 42


async def test_set_discord_to_steam_id_creates_mapping_file(tmp_path):
    file = str(tmp_path / "mapping.json")
    steam = SteamAPI("test", file)

    await steam.set_discord_to_steam_id_mapping(7, 42)

    mapping = json.loads(Path(file).read_text())
    assert mapping["7"] == 42


async def test_set_discord_to_steam_id_mapping_updates_existing_mapping(setup_mapping):
    steam = SteamAPI("test", str(setup_mapping))

    await steam.set_discord_to_steam_id_mapping(0, 42)

    mapping = json.loads(setup_mapping.read_text())
    assert mapping["0"] == 42


async def test_set_discord_to_steam_id_mapping_applies_to_games_in_common(setup_mapping):
    steam = SteamAPI("test", str(setup_mapping))
    await steam.set_discord_to_steam_id_mapping(0, 1)

    games, counts = await steam.get_games_in_common([0, 2])

    assert games == {"MECCHA CHAMELEON", "just volleyball"}
    assert counts[0] == 3
    assert counts[2] == 3
