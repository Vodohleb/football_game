from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import WalletTransactionType
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.modules.economy import repository as economy_repo
from app.modules.economy.models import WalletTransaction, XpAward
from app.modules.profiles import repository as profiles_repo
from app.services import wallet_service
from app.services.xp_service import level_for_xp


@dataclass(slots=True)
class XpGrantResult:
    award: XpAward
    already_applied: bool = False


@dataclass(slots=True)
class RewardResult:
    coins_transaction: WalletTransaction | None
    xp_award: XpAward | None
    already_applied: bool = False


def _validate_existing_award(award: XpAward, amount: int) -> XpAward:
    if award.amount != amount:
        raise ConflictError(
            "Idempotency key was already used with a different XP amount"
        )
    return award


async def grant_xp(
    db: AsyncSession,
    user_id: UUID,
    amount: int,
    *,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    description: str | None = None,
) -> XpGrantResult:
    if amount <= 0:
        raise BadRequestError("XP amount must be positive")

    if idempotency_key:
        existing = await economy_repo.get_xp_award_by_key(
            db, user_id, idempotency_key
        )
        if existing is not None:
            return XpGrantResult(
                _validate_existing_award(existing, amount),
                already_applied=True,
            )

    wallet = await economy_repo.get_wallet_for_update(db, user_id)
    if wallet is None:
        raise NotFoundError("Wallet not found")

    profile = await profiles_repo.get_profile_for_update(db, user_id)
    if profile is None:
        raise NotFoundError("Profile not found")

    if idempotency_key:
        existing = await economy_repo.get_xp_award_by_key(
            db, user_id, idempotency_key
        )
        if existing is not None:
            return XpGrantResult(
                _validate_existing_award(existing, amount),
                already_applied=True,
            )

    old_level = profile.level
    new_xp = profile.xp + amount
    new_level = level_for_xp(
        new_xp,
        coefficient=settings.xp_level_coefficient,
        max_level=settings.max_level,
    )

    profile.xp = new_xp
    profile.level = new_level

    award = XpAward(
        user_id=user_id,
        amount=amount,
        xp_after=new_xp,
        old_level=old_level,
        new_level=new_level,
        level_up=new_level > old_level,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        description=description,
    )
    db.add(award)

    if new_level > old_level and settings.level_up_reward_coins > 0:
        await wallet_service.process_transaction(
            db,
            user_id=user_id,
            amount=settings.level_up_reward_coins,
            transaction_type=WalletTransactionType.GAME_REWARD,
            idempotency_key=f"levelup:{new_level}",
            description=f"Level up reward (level {new_level})",
        )

    await db.flush()
    return XpGrantResult(award)


async def grant_game_rewards(
    db: AsyncSession,
    user_id: UUID,
    *,
    coins: int,
    xp: int,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    description: str | None = None,
) -> RewardResult:
    if coins < 0 or xp < 0:
        raise BadRequestError("Reward amounts must not be negative")
    if coins == 0 and xp == 0:
        raise BadRequestError("Reward must contain coins or XP")

    if idempotency_key:
        existing_transaction = await economy_repo.get_transaction_by_key(
            db, user_id, idempotency_key
        )
        existing_award = await economy_repo.get_xp_award_by_key(
            db, user_id, idempotency_key
        )
        if existing_transaction is not None or existing_award is not None:
            return RewardResult(
                coins_transaction=existing_transaction,
                xp_award=existing_award,
                already_applied=True,
            )

    coins_transaction: WalletTransaction | None = None
    if coins > 0:
        coins_transaction = await wallet_service.process_transaction(
            db,
            user_id=user_id,
            amount=coins,
            transaction_type=WalletTransactionType.GAME_REWARD,
            reference_id=reference_id,
            idempotency_key=idempotency_key,
            description=description,
        )

    xp_award: XpAward | None = None
    if xp > 0:
        result = await grant_xp(
            db,
            user_id,
            xp,
            reference_id=reference_id,
            idempotency_key=idempotency_key,
            description=description,
        )
        xp_award = result.award

    return RewardResult(
        coins_transaction=coins_transaction,
        xp_award=xp_award,
        already_applied=False,
    )
