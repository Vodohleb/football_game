from app.services.xp_service import level_for_xp, level_threshold, xp_progress


def test_level_thresholds() -> None:
    assert [level_threshold(level) for level in range(1, 6)] == [
        0,
        100,
        250,
        450,
        700,
    ]
    assert level_threshold(10) == 2700


def test_level_for_xp() -> None:
    assert level_for_xp(0) == 1
    assert level_for_xp(99) == 1
    assert level_for_xp(100) == 2
    assert level_for_xp(249) == 2
    assert level_for_xp(250) == 3
    assert level_for_xp(699) == 4
    assert level_for_xp(700) == 5


def test_level_for_xp_respects_max_level() -> None:
    assert level_for_xp(10**9, max_level=5) == 5


def test_progress_at_level_start() -> None:
    progress = xp_progress(100)

    assert progress.level == 2
    assert progress.current_level_xp == 100
    assert progress.next_level_xp == 250
    assert progress.xp_to_next_level == 150
    assert progress.progress_percent == 0.0


def test_progress_mid_level() -> None:
    progress = xp_progress(175)

    assert progress.level == 2
    assert progress.progress_percent == 50.0


def test_progress_at_max_level() -> None:
    progress = xp_progress(10**9, max_level=5)

    assert progress.level == 5
    assert progress.next_level_xp is None
    assert progress.xp_to_next_level == 0
    assert progress.progress_percent == 100.0
