from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.modules.cards import repository as cards_repo
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.cards.service import build_card_read
from app.modules.players.models import PlayerCatalog
from app.modules.squads import repository as repo
from app.modules.squads.formations import FORMATIONS, Formation, FormationSlot
from app.modules.squads.models import Squad, SquadPlayer
from app.modules.squads.schemas import (
    FormationRead,
    FormationSlotRead,
    SquadCreateRequest,
    SquadPlayerRead,
    SquadPlayersReplaceRequest,
    SquadRatingRead,
    SquadRead,
    SquadSummary,
    SquadUpdateRequest,
)

SquadEntry = tuple[SquadPlayer, UserCard, PlayerCard, PlayerCatalog]
CardEntry = tuple[UserCard, PlayerCard, PlayerCatalog]


async def _get_squad_or_404(
    db: AsyncSession, user_id: UUID, squad_id: UUID
) -> Squad:
    squad = await repo.get_squad(db, user_id, squad_id)
    if squad is None:
        raise NotFoundError("Squad not found")
    return squad


def _formation(squad: Squad) -> Formation:
    formation = FORMATIONS.get(squad.formation)
    if formation is None:
        raise NotFoundError("Squad formation not found")
    return formation


def _slot_map(formation: Formation) -> dict[str, FormationSlot]:
    return {slot.slot_id: slot for slot in formation.slots}


async def _load_entries(
    db: AsyncSession, squad: Squad
) -> list[SquadEntry]:
    players = await repo.list_squad_players(db, squad.id)
    if not players:
        return []

    rows = await cards_repo.get_user_cards_by_ids(
        db, squad.user_id, [player.user_card_id for player in players]
    )
    by_card_id = {
        user_card.id: (user_card, card, player)
        for user_card, card, player in rows
    }

    entries: list[SquadEntry] = []
    for squad_player in players:
        entry = by_card_id.get(squad_player.user_card_id)
        if entry is not None:
            entries.append((squad_player, *entry))
    return entries


async def _load_requested_cards(
    db: AsyncSession, user_id: UUID, card_ids: list[UUID]
) -> dict[UUID, CardEntry]:
    unique_ids = list(dict.fromkeys(card_ids))
    rows = await cards_repo.get_user_cards_by_ids(db, user_id, unique_ids)
    by_id = {
        user_card.id: (user_card, card, player)
        for user_card, card, player in rows
    }

    result: dict[UUID, CardEntry] = {}
    for card_id in unique_ids:
        entry = by_id.get(card_id)
        if entry is None:
            raise NotFoundError("Card not found")
        user_card, _, _ = entry
        if not user_card.is_active:
            raise ConflictError("Card is not active", code="CARD_INACTIVE")
        result[card_id] = entry
    return result


def _validate_slot_card(
    slot: FormationSlot,
    card: PlayerCard,
    player: PlayerCatalog,
) -> None:
    effective_position = card.position or player.primary_position
    if (
        effective_position != slot.position
        and slot.position not in player.secondary_positions
    ):
        raise BadRequestError(
            "Card cannot play in this slot position",
            code="POSITION_MISMATCH",
        )


def _squad_read(squad: Squad, entries: list[SquadEntry]) -> SquadRead:
    formation = _formation(squad)
    slot_order = {
        slot.slot_id: index for index, slot in enumerate(formation.slots)
    }
    entries = sorted(
        entries, key=lambda entry: slot_order.get(entry[0].slot_id, 999)
    )

    players = [
        SquadPlayerRead(
            id=squad_player.id,
            slot_id=squad_player.slot_id,
            position=squad_player.position,
            user_card_id=squad_player.user_card_id,
            card=build_card_read(card, player),
        )
        for squad_player, _, card, player in entries
    ]
    ratings = [card.overall_rating for _, _, card, _ in entries]
    rating = round(sum(ratings) / len(ratings), 2) if ratings else 0.0

    return SquadRead(
        id=squad.id,
        name=squad.name,
        formation=squad.formation,
        is_active=squad.is_active,
        players=players,
        rating=rating,
        filled_slots=len(players),
        total_slots=len(formation.slots),
        created_at=squad.created_at,
        updated_at=squad.updated_at,
    )


async def list_squads(
    db: AsyncSession, user_id: UUID
) -> list[SquadSummary]:
    squads = await repo.list_squads(db, user_id)
    counts = await repo.count_players_by_squads(
        db, [squad.id for squad in squads]
    )
    return [
        SquadSummary(
            id=squad.id,
            name=squad.name,
            formation=squad.formation,
            is_active=squad.is_active,
            players_count=counts.get(squad.id, 0),
            created_at=squad.created_at,
            updated_at=squad.updated_at,
        )
        for squad in squads
    ]


async def get_squad_detail(
    db: AsyncSession, user_id: UUID, squad_id: UUID
) -> SquadRead:
    squad = await _get_squad_or_404(db, user_id, squad_id)
    entries = await _load_entries(db, squad)
    return _squad_read(squad, entries)


async def create_squad(
    db: AsyncSession, user_id: UUID, payload: SquadCreateRequest
) -> SquadRead:
    squad_count = await repo.count_squads(db, user_id)
    activate = payload.is_active or squad_count == 0
    if activate:
        await repo.deactivate_all_squads(db, user_id)

    squad = Squad(
        user_id=user_id,
        name=payload.name,
        formation=payload.formation,
        is_active=activate,
    )
    db.add(squad)
    await db.commit()
    await db.refresh(squad)
    return _squad_read(squad, [])


async def update_squad(
    db: AsyncSession, user_id: UUID, squad_id: UUID, payload: SquadUpdateRequest
) -> SquadRead:
    updated_fields = payload.model_fields_set
    if not updated_fields:
        raise BadRequestError("No fields to update")

    squad = await _get_squad_or_404(db, user_id, squad_id)

    if "formation" in updated_fields:
        if payload.formation is None:
            raise BadRequestError("Formation cannot be empty")
        if payload.formation != squad.formation:
            players = await repo.list_squad_players(db, squad.id)
            if players:
                raise ConflictError(
                    "Clear the squad before changing formation",
                    code="SQUAD_FORMATION_LOCKED",
                )
            squad.formation = payload.formation

    if "name" in updated_fields:
        if payload.name is None:
            raise BadRequestError("Name cannot be empty")
        squad.name = payload.name

    if "is_active" in updated_fields:
        if payload.is_active is None:
            raise BadRequestError("is_active cannot be null")
        if payload.is_active and not squad.is_active:
            await repo.deactivate_all_squads(db, user_id)
            squad.is_active = True
        elif not payload.is_active:
            squad.is_active = False

    await db.commit()
    await db.refresh(squad)
    return await get_squad_detail(db, user_id, squad.id)


async def delete_squad(
    db: AsyncSession, user_id: UUID, squad_id: UUID
) -> None:
    squad = await _get_squad_or_404(db, user_id, squad_id)
    await db.delete(squad)
    await db.commit()


async def replace_players(
    db: AsyncSession,
    user_id: UUID,
    squad_id: UUID,
    payload: SquadPlayersReplaceRequest,
) -> SquadRead:
    squad = await _get_squad_or_404(db, user_id, squad_id)
    formation = _formation(squad)
    slots = _slot_map(formation)

    if len(payload.players) > len(formation.slots):
        raise BadRequestError("Squad cannot contain more than 11 players")

    seen_slots: set[str] = set()
    seen_cards: set[UUID] = set()
    for item in payload.players:
        if item.slot_id in seen_slots:
            raise BadRequestError("Duplicate slot", code="DUPLICATE_SLOT")
        seen_slots.add(item.slot_id)
        if item.user_card_id in seen_cards:
            raise BadRequestError("Duplicate card", code="DUPLICATE_CARD")
        seen_cards.add(item.user_card_id)
        if item.slot_id not in slots:
            raise BadRequestError(
                f"Unknown slot: {item.slot_id}", code="UNKNOWN_SLOT"
            )

    cards = await _load_requested_cards(
        db, user_id, [item.user_card_id for item in payload.players]
    )

    player_ids: set[UUID] = set()
    for item in payload.players:
        _, card, player = cards[item.user_card_id]
        _validate_slot_card(slots[item.slot_id], card, player)
        if player.id in player_ids:
            raise ConflictError(
                "Same player cannot be used twice",
                code="SAME_PLAYER_TWICE",
            )
        player_ids.add(player.id)

    await repo.delete_squad_players(db, squad.id)
    await db.flush()
    for item in payload.players:
        user_card, _, _ = cards[item.user_card_id]
        db.add(
            SquadPlayer(
                squad_id=squad.id,
                user_card_id=user_card.id,
                slot_id=item.slot_id,
                position=slots[item.slot_id].position,
            )
        )
    await db.commit()
    return await get_squad_detail(db, user_id, squad.id)


async def update_slot(
    db: AsyncSession,
    user_id: UUID,
    squad_id: UUID,
    slot_id: str,
    user_card_id: UUID | None,
) -> SquadRead:
    squad = await _get_squad_or_404(db, user_id, squad_id)
    formation = _formation(squad)
    slots = _slot_map(formation)
    slot = slots.get(slot_id)
    if slot is None:
        raise BadRequestError(f"Unknown slot: {slot_id}", code="UNKNOWN_SLOT")

    existing_players = await repo.list_squad_players(db, squad.id)
    existing_slot = next(
        (player for player in existing_players if player.slot_id == slot_id),
        None,
    )

    if user_card_id is None:
        if existing_slot is not None:
            await db.delete(existing_slot)
            await db.commit()
        return await get_squad_detail(db, user_id, squad.id)

    cards = await _load_requested_cards(db, user_id, [user_card_id])
    user_card, card, player = cards[user_card_id]
    _validate_slot_card(slot, card, player)

    if any(
        item.user_card_id == user_card.id and item.slot_id != slot_id
        for item in existing_players
    ):
        raise ConflictError(
            "Card is already used in this squad", code="DUPLICATE_CARD"
        )

    other_ids = [
        item.user_card_id
        for item in existing_players
        if item.slot_id != slot_id
    ]
    other_rows = await cards_repo.get_user_cards_by_ids(
        db, user_id, other_ids
    )
    if any(other_player.id == player.id for _, _, other_player in other_rows):
        raise ConflictError(
            "Same player cannot be used twice", code="SAME_PLAYER_TWICE"
        )

    if existing_slot is None:
        db.add(
            SquadPlayer(
                squad_id=squad.id,
                user_card_id=user_card.id,
                slot_id=slot_id,
                position=slot.position,
            )
        )
    else:
        existing_slot.user_card_id = user_card.id
        existing_slot.position = slot.position

    await db.commit()
    return await get_squad_detail(db, user_id, squad.id)


async def get_rating(
    db: AsyncSession, user_id: UUID, squad_id: UUID
) -> SquadRatingRead:
    squad = await _get_squad_or_404(db, user_id, squad_id)
    formation = _formation(squad)
    entries = await _load_entries(db, squad)
    ratings = [card.overall_rating for _, _, card, _ in entries]
    rating = round(sum(ratings) / len(ratings), 2) if ratings else 0.0
    return SquadRatingRead(
        rating=rating,
        filled_slots=len(entries),
        total_slots=len(formation.slots),
    )


def list_formations() -> list[FormationRead]:
    return [
        FormationRead(
            code=formation.code,
            name=formation.name,
            slots=[
                FormationSlotRead(
                    slot_id=slot.slot_id, position=slot.position
                )
                for slot in formation.slots
            ],
        )
        for formation in FORMATIONS.values()
    ]
