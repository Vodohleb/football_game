from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.achievements.models import Achievement
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.games.models import GameSession, GameType
from app.modules.packs.models import Pack, PackOpening, PackRarityProbability
from app.modules.players.models import PlayerCareerEntry, PlayerCatalog, PlayerFact
from app.modules.quests.models import Quest, UserQuest
from app.modules.ratings.models import Season


async def create_player(
    db: AsyncSession,
    *,
    external_id: str = "ext-1",
    full_name: str = "Alpha Player",
    short_name: str = "A. Player",
    nationality: str = "Argentina",
    primary_position: str = "ST",
    secondary_positions: list[str] | None = None,
    current_club: str = "Club A",
    league: str = "League One",
    birth_date: date | None = date(1995, 1, 1),
    photo_url: str | None = None,
    popularity_level: int = 3,
    quiz_enabled: bool = False,
    is_retired: bool = False,
    is_active: bool = True,
) -> PlayerCatalog:
    player = PlayerCatalog(
        external_id=external_id,
        full_name=full_name,
        short_name=short_name,
        nationality=nationality,
        primary_position=primary_position,
        secondary_positions=secondary_positions or [],
        current_club=current_club,
        league=league,
        birth_date=birth_date,
        photo_url=photo_url,
        popularity_level=popularity_level,
        quiz_enabled=quiz_enabled,
        is_retired=is_retired,
        is_active=is_active,
    )
    db.add(player)
    await db.flush()
    return player


async def create_card(
    db: AsyncSession,
    player: PlayerCatalog,
    *,
    card_name: str = "Alpha Base",
    position: str | None = None,
    rarity: str = "common",
    overall_rating: int = 75,
    pace: int = 70,
    shooting: int = 70,
    passing: int = 70,
    dribbling: int = 70,
    defending: int = 70,
    physical: int = 70,
    card_design: str | None = None,
    season: str = "2025/26",
    is_active: bool = True,
    club_name: str | None = None,
    league_name: str | None = None,
    nationality_name: str | None = None,
    nationality_code: str | None = None,
    card_version: int = 1,
    release_date: date | None = None,
) -> PlayerCard:
    card = PlayerCard(
        player_id=player.id,
        card_name=card_name,
        position=position,
        rarity=rarity,
        overall_rating=overall_rating,
        pace=pace,
        shooting=shooting,
        passing=passing,
        dribbling=dribbling,
        defending=defending,
        physical=physical,
        card_design=card_design or rarity,
        season=season,
        is_active=is_active,
        club_name=club_name,
        league_name=league_name,
        nationality_name=nationality_name,
        nationality_code=nationality_code,
        card_version=card_version,
        release_date=release_date,
    )
    db.add(card)
    await db.flush()
    return card


async def create_career_entry(
    db: AsyncSession,
    player: PlayerCatalog,
    *,
    team_name: str = "Club A",
    team_type: str = "club",
    league: str | None = "League One",
    country: str | None = "Country A",
    position: str | None = None,
    start_date: date | None = date(2018, 7, 1),
    end_date: date | None = date(2022, 6, 30),
    appearances: int | None = 100,
    goals: int | None = 25,
    trophies: list[str] | None = None,
) -> PlayerCareerEntry:
    entry = PlayerCareerEntry(
        player_id=player.id,
        team_name=team_name,
        team_type=team_type,
        league=league,
        country=country,
        position=position,
        start_date=start_date,
        end_date=end_date,
        appearances=appearances,
        goals=goals,
        trophies=trophies or [],
        source="test-seed",
        verified_at=date(2025, 1, 1),
        is_active=True,
    )
    db.add(entry)
    await db.flush()
    return entry


async def create_fact(
    db: AsyncSession,
    player: PlayerCatalog,
    *,
    text: str = "Won the demo trophy.",
    fact_type: str = "trivia",
) -> PlayerFact:
    fact = PlayerFact(
        player_id=player.id,
        fact_type=fact_type,
        text=text,
        source="test-seed",
        source_url=None,
        verified_at=date(2025, 1, 1),
        is_active=True,
    )
    db.add(fact)
    await db.flush()
    return fact


async def create_user_card(
    db: AsyncSession,
    user_id: UUID,
    card: PlayerCard,
    *,
    acquired_from: str = "pack",
    acquired_at: datetime | None = None,
    is_active: bool = True,
) -> UserCard:
    user_card = UserCard(
        user_id=user_id,
        card_id=card.id,
        acquired_from=acquired_from,
        is_active=is_active,
    )
    if acquired_at is not None:
        user_card.acquired_at = acquired_at
    db.add(user_card)
    await db.flush()
    return user_card


async def create_pack(
    db: AsyncSession,
    *,
    code: str = "starter",
    name: str = "Starter Pack",
    description: str | None = None,
    price: int = 300,
    cards_count: int = 3,
    is_active: bool = True,
    available_from: datetime | None = None,
    available_to: datetime | None = None,
    category: str = "standard",
    min_rarity: str | None = None,
    special_names: list[str] | None = None,
    purchase_limit_per_user: int | None = None,
    purchase_limit_period: str | None = None,
    walkout_min_rarity: str | None = None,
    walkout_min_overall: int | None = None,
) -> Pack:
    pack = Pack(
        code=code,
        name=name,
        description=description,
        price=price,
        cards_count=cards_count,
        image_url=None,
        is_active=is_active,
        available_from=available_from,
        available_to=available_to,
        category=category,
        min_rarity=min_rarity,
        special_names=special_names,
        purchase_limit_per_user=purchase_limit_per_user,
        purchase_limit_period=purchase_limit_period,
        walkout_min_rarity=walkout_min_rarity,
        walkout_min_overall=walkout_min_overall,
    )
    db.add(pack)
    await db.flush()
    return pack


async def create_probability(
    db: AsyncSession,
    pack: Pack,
    *,
    rarity: str = "common",
    probability: Decimal = Decimal("100.00"),
    guaranteed: bool = False,
    min_rating: int | None = None,
    max_rating: int | None = None,
) -> PackRarityProbability:
    row = PackRarityProbability(
        pack_id=pack.id,
        rarity=rarity,
        probability=probability,
        guaranteed=guaranteed,
        min_rating=min_rating,
        max_rating=max_rating,
    )
    db.add(row)
    await db.flush()
    return row


async def create_game_type(
    db: AsyncSession,
    *,
    code: str = "draft",
    name: str = "Draft",
    description: str | None = None,
    config: dict[str, Any] | None = None,
    is_active: bool = True,
) -> GameType:
    game_type = GameType(
        code=code,
        name=name,
        description=description,
        config=config or {},
        is_active=is_active,
    )
    db.add(game_type)
    await db.flush()
    return game_type


async def create_game_session(
    db: AsyncSession,
    user_id: UUID,
    game_type: GameType,
    *,
    status: str = "STARTED",
    started_at: datetime | None = None,
    expires_at: datetime | None = None,
    completed_at: datetime | None = None,
    score: int | None = None,
    duration_seconds: int | None = None,
) -> GameSession:
    now = datetime.now(UTC)
    session = GameSession(
        user_id=user_id,
        game_type_id=game_type.id,
        status=status,
        started_at=started_at or now,
        expires_at=expires_at or now + timedelta(minutes=5),
        completed_at=completed_at,
        score=score,
        duration_seconds=duration_seconds,
    )
    db.add(session)
    await db.flush()
    return session


async def create_season(
    db: AsyncSession,
    *,
    code: str = "season-test",
    name: str = "Test Season",
    starts_at: datetime | None = None,
    ends_at: datetime | None = None,
    is_active: bool = True,
) -> Season:
    now = datetime.now(UTC)
    season = Season(
        code=code,
        name=name,
        starts_at=starts_at or now - timedelta(days=30),
        ends_at=ends_at or now + timedelta(days=30),
        is_active=is_active,
    )
    db.add(season)
    await db.flush()
    return season


async def create_quest(
    db: AsyncSession,
    *,
    code: str = "daily_play",
    title: str = "Daily Play",
    description: str | None = None,
    event_type: str = "PLAY_GAME",
    target_value: int = 1,
    reward_coins: int = 50,
    reward_xp: int = 20,
    period: str = "daily",
    is_active: bool = True,
    sort_order: int = 0,
) -> Quest:
    quest = Quest(
        code=code,
        title=title,
        description=description,
        event_type=event_type,
        target_value=target_value,
        reward_coins=reward_coins,
        reward_xp=reward_xp,
        period=period,
        is_active=is_active,
        sort_order=sort_order,
    )
    db.add(quest)
    await db.flush()
    return quest


async def create_user_quest(
    db: AsyncSession,
    user_id: UUID,
    quest: Quest,
    *,
    period_key: str,
    progress: int = 0,
    status: str = "AVAILABLE",
    completed_at: datetime | None = None,
    claimed_at: datetime | None = None,
) -> UserQuest:
    user_quest = UserQuest(
        user_id=user_id,
        quest_id=quest.id,
        period_key=period_key,
        progress=progress,
        status=status,
        completed_at=completed_at,
        claimed_at=claimed_at,
    )
    db.add(user_quest)
    await db.flush()
    return user_quest


async def create_achievement(
    db: AsyncSession,
    *,
    code: str = "first_game",
    title: str = "First Game",
    description: str | None = None,
    condition_type: str = "GAMES_PLAYED",
    condition_value: int = 1,
    reward_coins: int = 100,
    reward_xp: int = 50,
    is_active: bool = True,
) -> Achievement:
    achievement = Achievement(
        code=code,
        title=title,
        description=description,
        icon_url=None,
        condition_type=condition_type,
        condition_value=condition_value,
        reward_coins=reward_coins,
        reward_xp=reward_xp,
        is_active=is_active,
    )
    db.add(achievement)
    await db.flush()
    return achievement


async def create_pack_opening(
    db: AsyncSession,
    user_id: UUID,
    pack: Pack,
    *,
    idempotency_key: str = "test-opening",
    coins_spent: int = 0,
    balance_after: int = 1000,
    cards_received: list[str] | None = None,
) -> PackOpening:
    opening = PackOpening(
        user_id=user_id,
        pack_id=pack.id,
        coins_spent=coins_spent,
        balance_after=balance_after,
        cards_received=cards_received or [],
        idempotency_key=idempotency_key,
    )
    db.add(opening)
    await db.flush()
    return opening
