from datetime import date

from app.modules.players.importers.base import PlayerRecord
from app.modules.players.importers.deduplicator import (
    find_candidate,
    is_ambiguous,
)
from app.modules.players.importers.mapper import (
    normalize_position,
    parse_date,
    short_name,
)
from app.modules.players.importers.thesportsdb_importer import TheSportsDbImporter
from app.modules.players.models import PlayerCatalog
from app.modules.players.rating_engine import (
    attributes_from_overall,
    calculate_attributes,
    rarity_for,
)


def _record(**overrides: object) -> PlayerRecord:
    values: dict[str, object] = {
        "external_id": "ext-1",
        "full_name": "Kylian Mbappe",
        "short_name": "K. Mbappe",
        "nationality": "France",
        "primary_position": "ST",
        "current_club": "Real Madrid",
        "league": "La Liga",
        "birth_date": date(1998, 12, 20),
        "provider": "test",
    }
    values.update(overrides)
    return PlayerRecord(**values)  # type: ignore[arg-type]


def test_position_and_date_normalization() -> None:
    assert normalize_position("goalkeeper") == "GK"
    assert normalize_position("Left Winger") == "LW"
    assert normalize_position("unknown") == "CM"
    assert parse_date("1998-12-20") == date(1998, 12, 20)
    assert parse_date("20/12/1998") == date(1998, 12, 20)
    assert parse_date("") is None
    assert short_name("Kylian Mbappe") == "K. Mbappe"


def test_rating_engine_is_deterministic_and_bounded() -> None:
    record = _record()
    first = calculate_attributes(record)
    second = calculate_attributes(record)
    assert first == second
    assert 1 <= first["overall_rating"] <= 99
    for key in ("pace", "shooting", "passing", "dribbling", "defending", "physical"):
        assert 1 <= first[key] <= 99

    keeper = calculate_attributes(_record(primary_position="GK"))
    assert keeper["overall_rating"] == first["overall_rating"]
    assert "goalkeeper_diving" in keeper
    assert "goalkeeper_reflexes" in keeper


def test_attributes_from_overall_and_rarity() -> None:
    stats = attributes_from_overall("ST", 91, variation_seed=1234)
    assert stats["overall_rating"] == 91
    assert stats["shooting"] >= 90
    assert rarity_for(91) == "legend"
    assert rarity_for(75) == "rare"


def test_deduplicator_matches_by_name_and_birth_date() -> None:
    player = PlayerCatalog(
        external_id="real:mbappe",
        full_name="Kylian Mbappe",
        short_name="K. Mbappe",
        nationality="France",
        primary_position="ST",
        secondary_positions=[],
        current_club="Real Madrid",
        league="La Liga",
        birth_date=date(1998, 12, 20),
        external_ids={"test": "ext-1"},
        is_active=True,
    )
    candidate = find_candidate(_record(), [player])
    assert candidate is not None
    assert candidate.score >= 0.85
    assert not is_ambiguous(candidate)


def test_thesportsdb_mapping() -> None:
    importer = TheSportsDbImporter()
    record = importer._map(
        {
            "idPlayer": "34146",
            "strPlayer": "Jude Bellingham",
            "strNationality": "England",
            "strTeam": "Real Madrid",
            "strLeague": "Spanish La Liga",
            "dateBorn": "2003-06-29",
            "strPosition": "Central Midfield",
            "strHeight": "1.86 m",
            "strSide": "Right",
            "strThumb": "https://example.invalid/jude.png",
        }
    )
    assert record is not None
    assert record.primary_position == "CM"
    assert record.height_cm == 186
    assert record.preferred_foot == "right"
    assert record.provider == "thesportsdb"
