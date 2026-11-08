import secrets
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import QuestEventType, WalletTransactionType
from app.core.exceptions import (
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.modules.achievements import service as achievement_service
from app.modules.cards import repository as cards_repo
from app.modules.cards.models import PlayerCard, UserCard
from app.modules.cards.service import build_user_card_read
from app.modules.economy import repository as economy_repo
from app.modules.packs import repository as repo
from app.modules.packs.models import Pack, PackOpening, PackRarityProbability
from app.modules.packs.schemas import (
    PackOpenData,
    PackOpeningRead,
    PackProbabilityRead,
    PackRead,
)
from app.modules.players.models import PlayerCatalog
from app.modules.quests import service as quest_service
from app.services import wallet_service
from app.utils.pagination import PageParams
from app.utils.time import utcnow

logger = get_logger(__name__)

CardPool = list[tuple[PlayerCard, PlayerCatalog]]
RarityWeights = list[tuple[str, int]]

RARITY_RANK = {
    "common": 1,
    "rare": 2,
    "special": 3,
    "world_class": 4,
    "icon": 5,
    "legend": 6,
}


def build_pack_read(pack: Pack) -> PackRead:
    return PackRead(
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
            PackProbabilityRead(
                rarity=probability.rarity,
                probability=float(probability.probability),
                guaranteed=probability.guaranteed,
                min_rating=probability.min_rating,
                max_rating=probability.max_rating,
            )
            for probability in pack.probabilities
        ],
    )


def is_available(pack: Pack, now) -> bool:
    if not pack.is_active:
        return False
    if pack.available_from is not None and pack.available_from > now:
        return False
    if pack.available_to is not None and pack.available_to < now:
        return False
    return True


def build_weights(
    probabilities: list[PackRarityProbability],
) -> RarityWeights:
    return [
        (probability.rarity, int(probability.probability * 100))
        for probability in probabilities
    ]


def choose_rarity(weights: RarityWeights, roll: int) -> str:
    cumulative = 0
    for rarity, weight in weights:
        cumulative += weight
        if roll < cumulative:
            return rarity
    return weights[-1][0]


def _validate_probabilities(
    probabilities: list[PackRarityProbability], cards_count: int
) -> None:
    if not probabilities:
        raise ConflictError(
            "Pack has no configured contents", code="PACK_UNAVAILABLE"
        )

    total = sum(
        (probability.probability for probability in probabilities), Decimal("0")
    )
    if total != Decimal("100.00"):
        raise ConflictError(
            "Pack probabilities must sum to 100", code="PACK_UNAVAILABLE"
        )

    guaranteed_count = sum(
        1 for probability in probabilities if probability.guaranteed
    )
    if guaranteed_count > 1:
        raise ConflictError(
            "Pack cannot have more than one guaranteed rarity",
            code="PACK_UNAVAILABLE",
        )

    if cards_count <= 0:
        raise ConflictError(
            "Pack card count must be positive", code="PACK_UNAVAILABLE"
        )


async def _load_pools(
    db: AsyncSession,
    probabilities: list[PackRarityProbability],
    pack: Pack,
) -> dict[str, CardPool]:
    pools: dict[str, CardPool] = {}

    for probability in probabilities:
        stmt = (
            select(PlayerCard, PlayerCatalog)
            .join(PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id)
            .where(
                PlayerCard.rarity == probability.rarity,
                PlayerCard.is_active.is_(True),
                PlayerCatalog.is_active.is_(True),
            )
        )
        if probability.min_rating is not None:
            stmt = stmt.where(
                PlayerCard.overall_rating >= probability.min_rating
            )
        if probability.max_rating is not None:
            stmt = stmt.where(
                PlayerCard.overall_rating <= probability.max_rating
            )
        if probability.rarity == "special" and pack.special_names:
            stmt = stmt.where(
                PlayerCard.special_name.in_(pack.special_names)
            )

        rows = (await db.execute(stmt)).all()
        if not rows:
            raise ConflictError(
                f"No available cards for rarity {probability.rarity}",
                code="PACK_UNAVAILABLE",
            )
        pools[probability.rarity] = [
            (card, player) for card, player in rows
        ]

    if pack.min_rarity and pack.min_rarity not in pools:
        rows = (
            await db.execute(
                select(PlayerCard, PlayerCatalog)
                .join(
                    PlayerCatalog, PlayerCard.player_id == PlayerCatalog.id
                )
                .where(
                    PlayerCard.rarity == pack.min_rarity,
                    PlayerCard.is_active.is_(True),
                    PlayerCatalog.is_active.is_(True),
                )
            )
        ).all()
        if not rows:
            raise ConflictError(
                f"No available cards for minimum rarity {pack.min_rarity}",
                code="PACK_UNAVAILABLE",
            )
        pools[pack.min_rarity] = [
            (card, player) for card, player in rows
        ]

    return pools


def _draw_cards(
    probabilities: list[PackRarityProbability],
    pools: dict[str, CardPool],
    cards_count: int,
    min_rarity: str | None,
) -> CardPool:
    weights = build_weights(probabilities)
    total_weight = sum(weight for _, weight in weights)
    min_rank = RARITY_RANK.get(min_rarity or "", 0)
    floor_pool = pools.get(min_rarity) if min_rarity else None

    selected: CardPool = []
    used_ids: set[UUID] = set()

    for _ in range(cards_count):
        roll = secrets.randbelow(total_weight)
        rarity = choose_rarity(weights, roll)
        if (
            min_rank
            and RARITY_RANK.get(rarity, 0) < min_rank
            and floor_pool
        ):
            rarity = min_rarity or rarity
        pool = pools[rarity]
        candidates = [entry for entry in pool if entry[0].id not in used_ids]
        if not candidates:
            candidates = pool
        card, player = candidates[secrets.randbelow(len(candidates))]
        used_ids.add(card.id)
        selected.append((card, player))

    guaranteed = next(
        (probability for probability in probabilities if probability.guaranteed),
        None,
    )
    if guaranteed is not None and not any(
        card.rarity == guaranteed.rarity for card, _ in selected
    ):
        guaranteed_rarity = guaranteed.rarity
        if (
            min_rank
            and RARITY_RANK.get(guaranteed_rarity, 0) < min_rank
            and floor_pool
        ):
            guaranteed_rarity = min_rarity or guaranteed_rarity
        pool = pools[guaranteed_rarity]
        used_except_last = {card.id for card, _ in selected[:-1]}
        candidates = [entry for entry in pool if entry[0].id not in used_except_last]
        if not candidates:
            candidates = pool
        selected[-1] = candidates[secrets.randbelow(len(candidates))]

    return selected


def _purchase_period_start(
    period: str | None, now: datetime
) -> datetime | None:
    if period == "daily":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "weekly":
        start = now - timedelta(days=now.weekday())
        return start.replace(hour=0, minute=0, second=0, microsecond=0)
    return None


def _compute_result_meta(
    pack: Pack,
    selected: CardPool,
    user_cards: list[UserCard],
) -> dict:
    ranked = sorted(
        zip(user_cards, selected, strict=True),
        key=lambda item: (
            RARITY_RANK.get(item[1][0].rarity, 0),
            item[1][0].overall_rating,
        ),
        reverse=True,
    )
    top_user_card, (top_card, _) = ranked[0]
    threshold_rarity = pack.walkout_min_rarity or "icon"
    walkout = (
        RARITY_RANK.get(top_card.rarity, 0)
        >= RARITY_RANK.get(threshold_rarity, 5)
    )
    reason = "rarity" if walkout else None
    if (
        not walkout
        and pack.walkout_min_overall is not None
        and top_card.overall_rating >= pack.walkout_min_overall
    ):
        walkout = True
        reason = "overall"

    return {
        "walkout": walkout,
        "walkout_card_id": str(top_user_card.id) if walkout else None,
        "walkout_reason": reason,
        "top_rarity": top_card.rarity,
        "top_overall": top_card.overall_rating,
        "min_rarity": pack.min_rarity,
        "category": pack.category,
    }


async def list_packs(
    db: AsyncSession, page: PageParams
) -> tuple[list[PackRead], int]:
    packs, total = await repo.list_available_packs(db, now=utcnow(), page=page)
    return [build_pack_read(pack) for pack in packs], total


async def get_pack_detail(db: AsyncSession, pack_id: UUID) -> PackRead:
    pack = await repo.get_pack(db, pack_id)
    if pack is None or not is_available(pack, utcnow()):
        raise NotFoundError("Pack not found")
    return build_pack_read(pack)


async def _load_opened_cards(
    db: AsyncSession, user_id: UUID, card_ids: list[UUID]
) -> dict[UUID, tuple[UserCard, PlayerCard, PlayerCatalog]]:
    rows = await cards_repo.get_user_cards_by_ids(db, user_id, card_ids)
    return {
        user_card.id: (user_card, card, player)
        for user_card, card, player in rows
    }


def _result_meta_from_cards(
    pack: Pack, cards: list
) -> dict:
    if not cards:
        return {}
    best = max(
        cards,
        key=lambda card: (
            RARITY_RANK.get(card.card.rarity, 0),
            card.card.overall_rating,
        ),
    )
    threshold = pack.walkout_min_rarity or "icon"
    walkout = (
        RARITY_RANK.get(best.card.rarity, 0)
        >= RARITY_RANK.get(threshold, 5)
    ) or (
        pack.walkout_min_overall is not None
        and best.card.overall_rating >= pack.walkout_min_overall
    )
    return {
        "walkout": walkout,
        "walkout_card_id": str(best.id) if walkout else None,
        "walkout_reason": "rarity" if walkout else None,
        "top_rarity": best.card.rarity,
        "top_overall": best.card.overall_rating,
        "min_rarity": pack.min_rarity,
        "category": pack.category,
    }


async def _build_open_data(
    db: AsyncSession, opening: PackOpening, pack: Pack
) -> PackOpenData:
    ordered_ids = [UUID(value) for value in opening.cards_received]
    loaded = await _load_opened_cards(db, opening.user_id, ordered_ids)

    cards = []
    for card_id in ordered_ids:
        entry = loaded.get(card_id)
        if entry is not None:
            cards.append(build_user_card_read(*entry))

    meta = opening.result_meta or _result_meta_from_cards(pack, cards)

    return PackOpenData(
        opening_id=opening.id,
        pack_id=opening.pack_id,
        pack_code=pack.code,
        pack_name=pack.name,
        pack_category=pack.category,
        min_rarity=pack.min_rarity,
        coins_spent=opening.coins_spent,
        balance=opening.balance_after,
        cards=cards,
        walkout=bool(meta.get("walkout", False)),
        walkout_card_id=meta.get("walkout_card_id"),
        walkout_reason=meta.get("walkout_reason"),
        top_rarity=meta.get("top_rarity"),
    )


async def _create_opening(db: AsyncSession, **values) -> PackOpening:
    opening = PackOpening(**values)
    db.add(opening)
    await db.flush()
    return opening


async def open_pack(
    db: AsyncSession,
    *,
    user_id: UUID,
    pack_id: UUID,
    idempotency_key: str,
) -> PackOpenData:
    existing = await repo.get_opening_by_key(db, user_id, idempotency_key)
    if existing is not None:
        opening, existing_pack = existing
        if opening.pack_id != pack_id:
            raise ConflictError(
                "Idempotency key was already used for another pack"
            )
        return await _build_open_data(db, opening, existing_pack)

    now = utcnow()
    pack = await repo.get_pack(db, pack_id)
    if pack is None:
        raise NotFoundError("Pack not found")
    if not is_available(pack, now):
        raise ConflictError("Pack is not available", code="PACK_UNAVAILABLE")

    probabilities = list(pack.probabilities)
    _validate_probabilities(probabilities, pack.cards_count)

    wallet = await economy_repo.get_wallet_for_update(db, user_id)
    if wallet is None:
        raise NotFoundError("Wallet not found")

    existing = await repo.get_opening_by_key(db, user_id, idempotency_key)
    if existing is not None:
        opening, existing_pack = existing
        if opening.pack_id != pack_id:
            raise ConflictError(
                "Idempotency key was already used for another pack"
            )
        return await _build_open_data(db, opening, existing_pack)

    if pack.purchase_limit_per_user is not None:
        since = _purchase_period_start(pack.purchase_limit_period, now)
        used = await repo.count_openings_since(
            db,
            user_id=user_id,
            pack_id=pack.id,
            since=since,
        )
        if used >= pack.purchase_limit_per_user:
            raise ConflictError(
                "Pack purchase limit reached",
                code="PACK_PURCHASE_LIMIT",
                details={
                    "limit": pack.purchase_limit_per_user,
                    "period": pack.purchase_limit_period,
                    "used": used,
                },
            )

    if pack.price > wallet.balance:
        raise InsufficientBalanceError(
            details={"balance": wallet.balance, "required": pack.price}
        )

    pools = await _load_pools(db, probabilities, pack)
    selected = _draw_cards(
        probabilities, pools, pack.cards_count, pack.min_rarity
    )

    opening_id = uuid.uuid4()
    if pack.price > 0:
        debit = await wallet_service.process_transaction(
            db,
            user_id=user_id,
            amount=-pack.price,
            transaction_type=WalletTransactionType.PACK_PURCHASE,
            reference_id=opening_id,
            idempotency_key=f"pack:{idempotency_key}",
            description=f"Pack purchase: {pack.name}",
        )
        balance_after = debit.balance_after
    else:
        balance_after = wallet.balance

    user_cards: list[UserCard] = []
    for card, _ in selected:
        user_card = UserCard(
            user_id=user_id,
            card_id=card.id,
            acquired_from="pack",
        )
        db.add(user_card)
        user_cards.append(user_card)
    await db.flush()

    result_meta = _compute_result_meta(pack, selected, user_cards)
    opening = await _create_opening(
        db,
        id=opening_id,
        user_id=user_id,
        pack_id=pack.id,
        coins_spent=pack.price,
        balance_after=balance_after,
        cards_received=[str(user_card.id) for user_card in user_cards],
        result_meta=result_meta,
        idempotency_key=idempotency_key,
    )
    await quest_service.add_progress(
        db, user_id, QuestEventType.OPEN_PACK.value, 1
    )
    await db.flush()
    await achievement_service.evaluate(db, user_id)
    await db.commit()

    logger.info(
        "pack_opened",
        user_id=str(user_id),
        pack_id=str(pack.id),
        opening_id=str(opening.id),
        cards_count=len(user_cards),
        coins_spent=pack.price,
    )

    cards = [
        build_user_card_read(user_card, card, player)
        for user_card, (card, player) in zip(
            user_cards, selected, strict=True
        )
    ]
    return PackOpenData(
        opening_id=opening.id,
        pack_id=pack.id,
        pack_code=pack.code,
        pack_name=pack.name,
        pack_category=pack.category,
        min_rarity=pack.min_rarity,
        coins_spent=pack.price,
        balance=balance_after,
        cards=cards,
        walkout=bool(result_meta.get("walkout", False)),
        walkout_card_id=result_meta.get("walkout_card_id"),
        walkout_reason=result_meta.get("walkout_reason"),
        top_rarity=result_meta.get("top_rarity"),
    )


async def list_history(
    db: AsyncSession, *, user_id: UUID, page: PageParams
) -> tuple[list[PackOpeningRead], int]:
    rows, total = await repo.list_openings(db, user_id=user_id, page=page)

    all_ids = [
        UUID(value)
        for opening, _ in rows
        for value in opening.cards_received
    ]
    loaded = await _load_opened_cards(db, user_id, all_ids)

    items: list[PackOpeningRead] = []
    for opening, pack in rows:
        ordered_ids = [UUID(value) for value in opening.cards_received]
        cards = [
            build_user_card_read(*loaded[card_id])
            for card_id in ordered_ids
            if card_id in loaded
        ]
        meta = opening.result_meta or _result_meta_from_cards(pack, cards)
        items.append(
            PackOpeningRead(
                id=opening.id,
                pack_id=opening.pack_id,
                pack_name=pack.name,
                coins_spent=opening.coins_spent,
                balance_after=opening.balance_after,
                cards=cards,
                walkout=bool(meta.get("walkout", False)),
                top_rarity=meta.get("top_rarity"),
                created_at=opening.created_at,
            )
        )

    return items, total
