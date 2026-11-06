from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401  (registers all ORM mappers for standalone use)
from app.core.constants import WalletTransactionType
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.modules.economy import repository as repo
from app.modules.economy.models import Wallet, WalletTransaction
from app.utils.pagination import PageParams

logger = get_logger(__name__)


def _validate_existing_transaction(
    transaction: WalletTransaction,
    amount: int,
    transaction_type: WalletTransactionType,
) -> WalletTransaction:
    if (
        transaction.amount != amount
        or transaction.type != transaction_type.value
    ):
        raise ConflictError(
            "Idempotency key was already used with different parameters"
        )
    return transaction


async def get_wallet(db: AsyncSession, user_id: UUID) -> Wallet:
    wallet = await repo.get_wallet(db, user_id)
    if wallet is None:
        raise NotFoundError("Wallet not found")
    return wallet


async def get_balance(db: AsyncSession, user_id: UUID) -> int:
    wallet = await get_wallet(db, user_id)
    return wallet.balance


async def get_transactions(
    db: AsyncSession,
    *,
    user_id: UUID,
    transaction_type: WalletTransactionType | None,
    page: PageParams,
) -> tuple[list[WalletTransaction], int]:
    return await repo.list_transactions(
        db,
        user_id=user_id,
        transaction_type=transaction_type.value if transaction_type else None,
        page=page,
    )


async def process_transaction(
    db: AsyncSession,
    *,
    user_id: UUID,
    amount: int,
    transaction_type: WalletTransactionType,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    description: str | None = None,
) -> WalletTransaction:
    if amount == 0:
        raise BadRequestError("Transaction amount must not be zero")

    if idempotency_key:
        existing = await repo.get_transaction_by_key(db, user_id, idempotency_key)
        if existing is not None:
            return _validate_existing_transaction(
                existing, amount, transaction_type
            )

    wallet = await repo.get_wallet_for_update(db, user_id)
    if wallet is None:
        raise NotFoundError("Wallet not found")

    if idempotency_key:
        existing = await repo.get_transaction_by_key(db, user_id, idempotency_key)
        if existing is not None:
            return _validate_existing_transaction(
                existing, amount, transaction_type
            )

    new_balance = wallet.balance + amount
    if new_balance < 0:
        raise InsufficientBalanceError(
            details={"balance": wallet.balance, "required": -amount}
        )

    wallet.balance = new_balance
    transaction = WalletTransaction(
        user_id=user_id,
        amount=amount,
        balance_after=new_balance,
        type=transaction_type.value,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        description=description,
    )
    db.add(transaction)
    await db.flush()
    logger.info(
        "wallet_transaction",
        user_id=str(user_id),
        transaction_id=str(transaction.id),
        amount=amount,
        transaction_type=transaction_type.value,
        balance_after=new_balance,
    )
    return transaction


async def credit(
    db: AsyncSession,
    *,
    user_id: UUID,
    amount: int,
    reason: str,
    transaction_type: WalletTransactionType = WalletTransactionType.GAME_REWARD,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    commit: bool = True,
) -> WalletTransaction:
    if amount <= 0:
        raise BadRequestError("Credit amount must be positive")

    transaction = await process_transaction(
        db,
        user_id=user_id,
        amount=amount,
        transaction_type=transaction_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        description=reason,
    )
    if commit:
        await db.commit()
        await db.refresh(transaction)
    return transaction


async def debit(
    db: AsyncSession,
    *,
    user_id: UUID,
    amount: int,
    reason: str,
    transaction_type: WalletTransactionType = WalletTransactionType.PACK_PURCHASE,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    commit: bool = True,
) -> WalletTransaction:
    if amount <= 0:
        raise BadRequestError("Debit amount must be positive")

    transaction = await process_transaction(
        db,
        user_id=user_id,
        amount=-amount,
        transaction_type=transaction_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        description=reason,
    )
    if commit:
        await db.commit()
        await db.refresh(transaction)
    return transaction
