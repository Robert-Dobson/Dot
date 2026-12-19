import asyncio
import json
import logging
from pathlib import Path

import requests

logger = logging.getLogger(__name__)


class SteamAPI:
    def __init__(self, api_key: str, mapping: str):
        self.lock = asyncio.Lock()  # only lock around mapping file
        self.api_key = api_key
        self.mapping_file = Path(mapping)

    def get_owned_games(self, steam_id: int) -> set[str]:
        """Use Steam API to get all owned games, including free ones, from the given steam_id. Throws on error"""
        # https://partner.steamgames.com/doc/webapi/iplayerservice
        payload = {
            "key": self.api_key,
            "steam_id": steam_id,
            "include_appinfo": True,
            "include_played_free_games": True,
            "appids_filter": 0,
        }

        try:
            response = requests.get("https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/", params=payload)
            if response.status_code != 200:
                logger.error(f"Failed to query steam API {response.status_code}")
                return set([])
            games = json.loads(response.text)["response"]["games"]
            return set(game["name"] for game in games)
        except requests.RequestException as e:
            logger.error(f"Network error when trying to query steam API: {e}")
        except KeyError as e:
            logger.error(f"KeyError when trying to parse steam API response: {e}")
        except ValueError as e:
            logger.error(f"ValueError when trying to decode json {e}")
        return set([])

    async def get_games_in_common(self, discord_ids: list[int]) -> tuple[set[str], dict[int, int]]:
        """
        Provided a list of discord ids, returns the games shared by their corresponding steam accounts
        AND a dictionary from discord id to number of games owned (useful for debugging).

        If there's an issue fetching a user's data, they're not included in the final shared games and their game count will be 0.
        """
        mapping = await self._read_mapping()
        shared_games: set[str] = set([])
        owned_games_count = {}
        for discord_id in discord_ids:
            steam_id = mapping[str(discord_id)]
            games = self.get_owned_games(steam_id)
            owned_games_count[discord_id] = len(games)
            if len(shared_games) == 0:
                shared_games = games
            elif len(games) != 0:
                shared_games = shared_games.intersection(games)
        return shared_games, owned_games_count

    async def set_discord_to_steam_id_mapping(self, discord_id: int, steam_id: int):
        """Updates internal discord to steam id mapping file"""
        mapping = await self._read_mapping()
        mapping[str(discord_id)] = steam_id
        await self._write_mapping(mapping)

    async def _read_mapping(self) -> dict[str, int]:
        async with self.lock:
            if self.mapping_file.exists():
                return json.loads(self.mapping_file.read_text())
            else:
                return {}

    async def _write_mapping(self, mapping: dict[str, int]):
        async with self.lock:
            self.mapping_file.write_text(json.dumps(mapping))
