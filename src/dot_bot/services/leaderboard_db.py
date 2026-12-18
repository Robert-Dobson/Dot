import asyncio
import json
from pathlib import Path


class LeaderboardDB:
    def __init__(self, file_path: str = "./leaderboard.json"):
        self.lock = asyncio.Lock()  # Lock around any leaderboard read/write operations
        self.file_path = Path(file_path)
        self.leaderboard_data = {}

    @classmethod
    async def create(cls, file_path: str = "./leaderboard.json"):
        db = cls(file_path)
        db.leaderboard_data = await db.load_leaderboard()
        return db

    async def load_leaderboard(self):
        """Load the leaderboard data from the JSON file."""
        if not self.file_path.exists():
            return {}
        async with self.lock:
            with open(self.file_path, "r") as f:
                return json.load(f)

    async def save_leaderboard(self):
        """Save the leaderboard data to the JSON file."""
        async with self.lock:
            with open(self.file_path, "w") as f:
                json.dump(self.leaderboard_data, f)

    async def increment_score(self, guild_id: str, user_id: str):
        """Increment the message count for a user in a specific guild."""
        async with self.lock:
            if guild_id not in self.leaderboard_data:
                self.leaderboard_data[guild_id] = {}

            if user_id in self.leaderboard_data[guild_id]:
                self.leaderboard_data[guild_id][user_id] += 1
            else:
                self.leaderboard_data[guild_id][user_id] = 1

    async def get_leaderboard(self, guild_id: str) -> list:
        """Get the leaderboard data for a specific guild, sorted by message count in descending order."""
        async with self.lock:
            if guild_id in self.leaderboard_data:
                return sorted(self.leaderboard_data[guild_id].items(), key=lambda x: x[1], reverse=True)
            else:
                return []
