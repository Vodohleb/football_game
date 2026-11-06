from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.economy.models import Wallet, WalletTransaction, XpAward
from app.utils.pagination import PageParams


async def get_wallet(db: AsyncSession, user_id: UUID) -> Wallet | None:
    result = await db.execute(select(Wallet).where(Wallet.user_id == user_id))
    return result.scalar_one_or_none()


async def get_wallet_for_update(db: AsyncSession, user_id: UUID) -> Wallet | None:
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == user_id).with_for_update()
    )
    return result.scalar_one_or_none()


async def get_transaction_by_key(
    db: AsyncSession, user_id: UUID, idempotency_key: str
) -> WalletTransaction | None:
    result = await db.execute(
        select(WalletTransaction).where(
            WalletTransaction.user_id == user_id,
            WalletTransaction.idempotency_key == idempotency_key,
        )
    )
    return result.scalar_one_or_none()


async def list_transactions(
    db: AsyncSession,
    *,
    user_id: UUID,
    transaction_type: str | None,
    page: PageParams,
) -> tuple[list[WalletTransaction], int]:
    conditions = [WalletTransaction.user_id == user_id]
    if transaction_type is not None:
        conditions.append(WalletTransaction.type == transaction_type)

    total = int(
        await db.scalar(
            select(func.count())
            .select_from(WalletTransaction)
            .where(*conditions)
        )
        or 0
    )

    result = await db.execute(
        select(WalletTransaction)
        .where(*conditions)
        .order_by(WalletTransaction.created_at.desc(), WalletTransaction.id)
        .offset(page.offset)
        .limit(page.limit)
    )
    return list(result.scalars().all()), total


async def get_xp_award_by_key(
    db: AsyncSession, user_id: UUID, idempotency_key: str
) -> XpAward | None:
    result = await db.execute(
        select(XpAward).where(
            XpAward.user_id == user_id,
            XpAward.idempotency_key == idempotency_key,
        )
    )
    return result.scalar_one_or_none()
