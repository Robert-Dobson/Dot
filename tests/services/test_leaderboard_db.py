import asyncio

import pytest

from dot_bot.services.leaderboard_db import LeaderboardDB


@pytest.fixture()
async def setup_leaderboard_db(tmp_path):
    # Use a temporary file for the leaderboard database during tests
    db_file = tmp_path / "leaderboard.json"
    leaderboard_db = await LeaderboardDB.create(file_path=str(db_file))
    yield leaderboard_db
    # Cleanup after test
    if db_file.exists():
        db_file.unlink()


async def test_get_leaderboard_empty(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild_id = "empty_guild"

    # Retrieve the leaderboard for a guild with no messages
    leaderboard = await leaderboard_db.get_leaderboard(guild_id)
    assert leaderboard == []


async def test_increment_score_and_get_leaderboard(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild_id = "test_guild"
    user_id = "test_user"

    # Increment score for the user
    await leaderboard_db.increment_score(guild_id, user_id)

    # Retrieve the leaderboard and check if the score is incremented
    leaderboard = await leaderboard_db.get_leaderboard(guild_id)
    assert len(leaderboard) == 1
    assert leaderboard[0][0] == user_id
    assert leaderboard[0][1] == 1

    # Increment score again and check if it increments correctly
    await leaderboard_db.increment_score(guild_id, user_id)
    leaderboard = await leaderboard_db.get_leaderboard(guild_id)
    assert len(leaderboard) == 1
    assert leaderboard[0][0] == user_id
    assert leaderboard[0][1] == 2


async def test_increment_score_multiple_users(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild_id = "multi_user_guild"
    user1_id = "user1"
    user2_id = "user2"

    # Increment scores for multiple users
    await leaderboard_db.increment_score(guild_id, user1_id)
    await leaderboard_db.increment_score(guild_id, user2_id)
    await leaderboard_db.increment_score(guild_id, user1_id)

    # Retrieve the leaderboard and check if the scores are correct
    leaderboard = await leaderboard_db.get_leaderboard(guild_id)
    assert len(leaderboard) == 2
    assert leaderboard[0][0] == user1_id
    assert leaderboard[0][1] == 2
    assert leaderboard[1][0] == user2_id
    assert leaderboard[1][1] == 1


async def test_increment_score_multiple_guilds(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild1_id = "guild1"
    guild2_id = "guild2"
    user_id = "test_user"

    # Increment scores for the same user in different guilds
    await leaderboard_db.increment_score(guild1_id, user_id)
    await leaderboard_db.increment_score(guild2_id, user_id)

    # Retrieve the leaderboard for each guild and check if the scores are correct
    leaderboard_guild1 = await leaderboard_db.get_leaderboard(guild1_id)
    leaderboard_guild2 = await leaderboard_db.get_leaderboard(guild2_id)

    assert len(leaderboard_guild1) == 1
    assert leaderboard_guild1[0][0] == user_id
    assert leaderboard_guild1[0][1] == 1

    assert len(leaderboard_guild2) == 1
    assert leaderboard_guild2[0][0] == user_id
    assert leaderboard_guild2[0][1] == 1


async def test_save_and_load_leaderboard(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild_id = "save_load_guild"
    user_id = "test_user"

    # Increment score for the user
    await leaderboard_db.increment_score(guild_id, user_id)

    # Save the leaderboard to the JSON file
    await leaderboard_db.save_leaderboard()

    # Create a new instance of LeaderboardDB to load from the saved file
    new_leaderboard_db = await LeaderboardDB.create(file_path=str(leaderboard_db.file_path))
    loaded_leaderboard = await new_leaderboard_db.get_leaderboard(guild_id)

    # Check if the loaded leaderboard matches the saved data
    assert len(loaded_leaderboard) == 1
    assert loaded_leaderboard[0][0] == user_id
    assert loaded_leaderboard[0][1] == 1


async def test_concurrent_increment_score(setup_leaderboard_db):
    leaderboard_db = setup_leaderboard_db
    guild_id = "concurrent_guild"
    user_id = "test_user"

    # Define a coroutine to increment the score multiple times
    async def increment_score_multiple_times(times):
        for _ in range(times):
            await leaderboard_db.increment_score(guild_id, user_id)

    # Run multiple coroutines concurrently to increment the score
    await asyncio.gather(
        increment_score_multiple_times(10),
        increment_score_multiple_times(15),
        increment_score_multiple_times(5),
    )

    # Retrieve the leaderboard and check if the score is correct
    leaderboard = await leaderboard_db.get_leaderboard(guild_id)
    assert len(leaderboard) == 1
    assert leaderboard[0][0] == user_id
    assert leaderboard[0][1] == 30  # Total increments: 10 + 15 + 5 = 30
