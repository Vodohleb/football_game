import pytest

from app.modules.games.minigames.penalty_logic import (
    DIFFICULTY_PROFILES,
    UnknownDifficultyError,
    choose_keeper_sector,
    keeper_read_chance,
    normalize_difficulty,
)


def test_supported_difficulties_and_legacy_alias() -> None:
    assert normalize_difficulty("easy") == "easy"
    assert normalize_difficulty("MEDIUM") == "medium"
    assert normalize_difficulty("normal") == "medium"
    assert normalize_difficulty(None) == "medium"
    with pytest.raises(UnknownDifficultyError):
        normalize_difficulty("impossible")


def test_read_chance_grows_with_difficulty() -> None:
    chances = [
        keeper_read_chance(key, [], 4)
        for key in ("easy", "medium", "hard", "expert")
    ]
    assert chances == sorted(chances)
    assert len(set(chances)) == 4


def test_expert_adapts_to_repeated_sector() -> None:
    history = [
        {"sector": 2, "goal": True},
        {"sector": 2, "goal": True},
        {"sector": 2, "goal": True},
    ]
    base = DIFFICULTY_PROFILES["expert"].read_chance
    assert keeper_read_chance("expert", history, 2) > base
    assert keeper_read_chance("expert", history, 7) == base


def test_easy_keeper_is_predictably_central() -> None:
    sector, read = choose_keeper_sector(
        difficulty="easy",
        shot_sector=1,
        history=[],
        read_roll=0.99,
        centre_roll=0.1,
        random_sector=8,
    )
    assert sector == 4
    assert read is False


def test_read_shot_covers_exact_sector() -> None:
    sector, read = choose_keeper_sector(
        difficulty="hard",
        shot_sector=6,
        history=[],
        read_roll=0.0,
        centre_roll=0.99,
        random_sector=1,
    )
    assert sector == 6
    assert read is True
