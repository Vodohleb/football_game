from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import FOOTBALL_POSITIONS
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.modules.admin import schemas
from app.modules.cards.models import PlayerCard
from app.modules.catalog.countries import nationality_code
from app.modules.games.models import GameQuestion, GameType
from app.modules.packs.models import Pack, PackRarityProbability
from app.modules.players.models import PlayerCatalog
from app.modules.users.models import User
from app.services import audit_service
from app.utils.pagination import PageParams


def _validate_card_position(position: str | None) -> None:
    if position is not None and position not in FOOTBALL_POSITIONS:
        raise BadRequestError(
            f"Unknown position: {position}", code="INVALID_POSITION"
        )


def _validate_positions(
    primary: str, secondary: list[str] | None
) -> None:
    if primary not in FOOTBALL_POSITIONS:
        raise BadRequestError(
            f"Unknown position: {primary}", code="INVALID_POSITION"
        )
    if secondary:
        invalid = [
            position
            for position in secondary
            if position not in FOOTBALL_POSITIONS
        ]
        if invalid:
            raise BadRequestError(
                f"Unknown positions: {invalid}", code="INVALID_POSITION"
            )


def _card_read(
    card: PlayerCard, player: PlayerCatalog
) -> schemas.AdminCardRead:
    return schemas.AdminCardRead(
        id=card.id,
        player_id=card.player_id,
        player_name=player.full_name,
        card_name=card.card_name,
        position=card.position,
        rarity=card.rarity,
        overall_rating=card.overall_rating,
        pace=card.pace,
        shooting=card.shooting,
        passing=card.passing,
        dribbling=card.dribbling,
        defending=card.defending,
        physical=card.physical,
        card_design=card.card_design,
        season=card.season,
        special_name=card.special_name,
        card_version=card.card_version,
        release_date=card.release_date,
        club_name=card.club_name or player.current_club,
        league_name=card.league_name or player.league,
        nationality_name=card.nationality_name or player.nationality,
        is_active=card.is_active,
        created_at=card.created_at,
    )


def _pack_read(pack: Pack) -> schemas.AdminPackRead:
    return schemas.AdminPackRead(
        id=pack.id,
        code=pack.code,
        name=pack.name,
        description=pack.description,
        price=pack.price,
        cards_count=pack.cards_count,
        image_url=pack.image_url,
        category=pack.category,
        min_rarity=pack.min_rarity,
        special_names=list(pack.special_names or []),
        purchase_limit_per_user=pack.purchase_limit_per_user,
        purchase_limit_period=pack.purchase_limit_period,
        walkout_min_rarity=pack.walkout_min_rarity,
        walkout_min_overall=pack.walkout_min_overall,
        is_active=pack.is_active,
        available_from=pack.available_from,
        available_to=pack.available_to,
        probabilities=[
            schemas.AdminPackProbabilityRead(
                rarity=probability.rarity,
                probability=float(probability.probability),
                guaranteed=probability.guaranteed,
                min_rating=probability.min_rating,
                max_rating=probability.max_rating,
            )
            for probability in pack.probabilities
        ],
    )


async def list_players(
    db: AsyncSession,
    page: PageParams,
    search: str | None,
    is_active: bool | None,
) -> tuple[list[schemas.AdminPlayerRead], int]:
    conditions = []
    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                PlayerCatalog.full_name.ilike(pattern),
                PlayerCatalog.short_name.ilike(pattern),
            )
        )
    if is_active is not None:
        conditions.append(PlayerCatalog.is_active.is_(is_active))

    total = int(
        await db.scalar(
            select(func.count())
            .select_from(PlayerCatalog)
            .where(*conditions)
        )
        or 0
    )
    result = await db.execute(
        select(PlayerCatalog)
        .where(*conditions)
        .order_by(PlayerCatalog.full_name, PlayerCatalog.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return [
        schemas.AdminPlayerRead.model_validate(player)
        for player in result.scalars().all()
    ], total


async def create_player(
    db: AsyncSession,
    admin: User,
    payload: schemas.AdminPlayerCreate,
) -> schemas.AdminPlayerRead:
    _validate_positions(
        payload.primary_position, payload.secondary_positions
    )
    player = PlayerCatalog(**payload.model_dump())
    db.add(player)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(
            "external_id already exists", code="EXTERNAL_ID_EXISTS"
        ) from exc

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="PLAYER_CREATE",
        entity_type="player",
        entity_id=str(player.id),
        details={"full_name": player.full_name},
    )
    await db.commit()
    await db.refresh(player)
    return schemas.AdminPlayerRead.model_validate(player)


async def update_player(
    db: AsyncSession,
    admin: User,
    player_id: UUID,
    payload: schemas.AdminPlayerUpdate,
) -> schemas.AdminPlayerRead:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    player = await db.get(PlayerCatalog, player_id)
    if player is None:
        raise NotFoundError("Player not found")

    primary = (
        payload.primary_position
        if "primary_position" in payload.model_fields_set
        and payload.primary_position is not None
        else player.primary_position
    )
    secondary = (
        payload.secondary_positions
        if "secondary_positions" in payload.model_fields_set
        else player.secondary_positions
    )
    _validate_positions(primary, secondary)

    for field in payload.model_fields_set:
        setattr(player, field, getattr(payload, field))

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="PLAYER_UPDATE",
        entity_type="player",
        entity_id=str(player.id),
        details={
            field: getattr(payload, field)
            for field in payload.model_fields_set
        },
    )
    await db.commit()
    await db.refresh(player)
    return schemas.AdminPlayerRead.model_validate(player)


async def list_cards(
    db: AsyncSession,
    page: PageParams,
    search: str | None,
    player_id: UUID | None,
) -> tuple[list[schemas.AdminCardRead], int]:
    conditions = []
    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                PlayerCard.card_name.ilike(pattern),
                PlayerCatalog.full_name.ilike(pattern),
            )
        )
    if player_id is not None:
        conditions.append(PlayerCard.player_id == player_id)

    base = (
        select(PlayerCard, PlayerCatalog)
        .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
        .where(*conditions)
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(
                base.with_only_columns(PlayerCard.id).subquery()
            )
        )
        or 0
    )
    result = await db.execute(
        base.order_by(PlayerCard.created_at.desc(), PlayerCard.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return [_card_read(card, player) for card, player in result.all()], total


async def create_card(
    db: AsyncSession,
    admin: User,
    payload: schemas.AdminCardCreate,
) -> schemas.AdminCardRead:
    player = await db.get(PlayerCatalog, payload.player_id)
    if player is None:
        raise NotFoundError("Player not found")
    _validate_card_position(payload.position)

    values = payload.model_dump()
    values.update(
        {
            "club_name": player.current_club,
            "league_name": player.league,
            "nationality_name": player.nationality,
            "nationality_code": nationality_code(player.nationality),
            "photo_url": player.photo_url,
            "release_date": date.today(),
            "card_version": values.get("card_version") or 1,
        }
    )
    card = PlayerCard(**values)
    db.add(card)
    await db.flush()
    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="CARD_CREATE",
        entity_type="card",
        entity_id=str(card.id),
        details={"card_name": card.card_name},
    )
    await db.commit()
    await db.refresh(card)
    return _card_read(card, player)


async def update_card(
    db: AsyncSession,
    admin: User,
    card_id: UUID,
    payload: schemas.AdminCardUpdate,
) -> schemas.AdminCardRead:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    card = await db.get(PlayerCard, card_id)
    if card is None:
        raise NotFoundError("Card not found")
    player = await db.get(PlayerCatalog, card.player_id)
    if player is None:
        raise NotFoundError("Player not found")
    if "position" in payload.model_fields_set:
        _validate_card_position(payload.position)

    for field in payload.model_fields_set:
        setattr(card, field, getattr(payload, field))

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="CARD_UPDATE",
        entity_type="card",
        entity_id=str(card.id),
        details={
            field: getattr(payload, field)
            for field in payload.model_fields_set
        },
    )
    await db.commit()
    await db.refresh(card)
    return _card_read(card, player)


async def list_packs(
    db: AsyncSession, page: PageParams
) -> tuple[list[schemas.AdminPackRead], int]:
    total = int(
        await db.scalar(select(func.count()).select_from(Pack)) or 0
    )
    result = await db.execute(
        select(Pack)
        .order_by(Pack.price, Pack.code)
        .offset(page.offset)
        .limit(page.limit)
    )
    return [_pack_read(pack) for pack in result.scalars().all()], total


async def create_pack(
    db: AsyncSession,
    admin: User,
    payload: schemas.AdminPackCreate,
) -> schemas.AdminPackRead:
    pack = Pack(**payload.model_dump())
    db.add(pack)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError(
            "Pack code already exists", code="PACK_CODE_EXISTS"
        ) from exc

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="PACK_CREATE",
        entity_type="pack",
        entity_id=str(pack.id),
        details={"code": pack.code},
    )
    await db.commit()
    await db.refresh(pack, ["probabilities"])
    return _pack_read(pack)


async def update_pack(
    db: AsyncSession,
    admin: User,
    pack_id: UUID,
    payload: schemas.AdminPackUpdate,
) -> schemas.AdminPackRead:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    pack = await db.get(Pack, pack_id)
    if pack is None:
        raise NotFoundError("Pack not found")

    for field in payload.model_fields_set:
        setattr(pack, field, getattr(payload, field))

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="PACK_UPDATE",
        entity_type="pack",
        entity_id=str(pack.id),
        details={
            field: str(getattr(payload, field))
            for field in payload.model_fields_set
        },
    )
    await db.commit()
    await db.refresh(pack, ["probabilities"])
    return _pack_read(pack)


async def replace_pack_probabilities(
    db: AsyncSession,
    admin: User,
    pack_id: UUID,
    probabilities: list[schemas.AdminPackProbabilityInput],
) -> schemas.AdminPackRead:
    pack = await db.get(Pack, pack_id)
    if pack is None:
        raise NotFoundError("Pack not found")
    if not probabilities:
        raise BadRequestError("At least one probability is required")

    guaranteed_count = sum(
        1 for item in probabilities if item.guaranteed
    )
    if guaranteed_count > 1:
        raise BadRequestError(
            "Only one guaranteed rarity is allowed",
            code="INVALID_PROBABILITIES",
        )

    total = sum(
        (Decimal(str(item.probability)) for item in probabilities),
        Decimal("0"),
    )
    if total != Decimal("100.00"):
        raise BadRequestError(
            "Probabilities must sum to 100",
            code="INVALID_PROBABILITIES",
            details={"total": str(total)},
        )

    for item in probabilities:
        if (
            item.min_rating is not None
            and item.max_rating is not None
            and item.min_rating > item.max_rating
        ):
            raise BadRequestError(
                "min_rating must not exceed max_rating",
                code="INVALID_PROBABILITIES",
            )

    await db.execute(
        delete(PackRarityProbability).where(
            PackRarityProbability.pack_id == pack.id
        )
    )
    for item in probabilities:
        db.add(
            PackRarityProbability(
                pack_id=pack.id,
                rarity=item.rarity,
                probability=Decimal(str(item.probability)),
                guaranteed=item.guaranteed,
                min_rating=item.min_rating,
                max_rating=item.max_rating,
            )
        )

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="PACK_PROBABILITIES_REPLACE",
        entity_type="pack",
        entity_id=str(pack.id),
        details={
            "probabilities": [
                item.model_dump(mode="json") for item in probabilities
            ]
        },
    )
    await db.commit()
    await db.refresh(pack, ["probabilities"])
    return _pack_read(pack)


async def list_questions(
    db: AsyncSession,
    page: PageParams,
    game_code: str | None,
) -> tuple[list[schemas.AdminQuestionRead], int]:
    conditions = []
    if game_code is not None:
        conditions.append(GameType.code == game_code)

    base = (
        select(GameQuestion, GameType)
        .join(GameType, GameQuestion.game_type_id == GameType.id)
        .where(*conditions)
    )
    total = int(
        await db.scalar(
            select(func.count()).select_from(
                base.with_only_columns(GameQuestion.id).subquery()
            )
        )
        or 0
    )
    result = await db.execute(
        base.order_by(GameQuestion.created_at.desc(), GameQuestion.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    items = [
        schemas.AdminQuestionRead(
            id=question.id,
            game_code=game_type.code,
            question_data=question.question_data,
            correct_answer=question.correct_answer,
            difficulty=question.difficulty,
            is_active=question.is_active,
            created_at=question.created_at,
        )
        for question, game_type in result.all()
    ]
    return items, total


async def create_question(
    db: AsyncSession,
    admin: User,
    payload: schemas.AdminQuestionCreate,
) -> schemas.AdminQuestionRead:
    game_type = await db.scalar(
        select(GameType).where(GameType.code == payload.game_code)
    )
    if game_type is None:
        raise NotFoundError("Game not found")

    question = GameQuestion(
        game_type_id=game_type.id,
        question_data=payload.question_data,
        correct_answer=payload.correct_answer,
        difficulty=payload.difficulty,
        is_active=payload.is_active,
    )
    db.add(question)
    await db.flush()
    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="QUESTION_CREATE",
        entity_type="question",
        entity_id=str(question.id),
        details={"game_code": game_type.code},
    )
    await db.commit()
    await db.refresh(question)
    return schemas.AdminQuestionRead(
        id=question.id,
        game_code=game_type.code,
        question_data=question.question_data,
        correct_answer=question.correct_answer,
        difficulty=question.difficulty,
        is_active=question.is_active,
        created_at=question.created_at,
    )


async def update_question(
    db: AsyncSession,
    admin: User,
    question_id: UUID,
    payload: schemas.AdminQuestionUpdate,
) -> schemas.AdminQuestionRead:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    question = await db.get(GameQuestion, question_id)
    if question is None:
        raise NotFoundError("Question not found")
    game_type = await db.get(GameType, question.game_type_id)
    if game_type is None:
        raise NotFoundError("Game not found")

    for field in payload.model_fields_set:
        setattr(question, field, getattr(payload, field))

    await audit_service.log_action(
        db,
        admin_user_id=admin.id,
        action="QUESTION_UPDATE",
        entity_type="question",
        entity_id=str(question.id),
        details={
            field: str(getattr(payload, field))
            for field in payload.model_fields_set
        },
    )
    await db.commit()
    await db.refresh(question)
    return schemas.AdminQuestionRead(
        id=question.id,
        game_code=game_type.code,
        question_data=question.question_data,
        correct_answer=question.correct_answer,
        difficulty=question.difficulty,
        is_active=question.is_active,
        created_at=question.created_at,
    )
