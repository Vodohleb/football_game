from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import WalletTransactionType
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.economy.schemas import (
    WalletDetail,
    WalletTransactionRead,
    XpProgressRead,
)
from app.modules.profiles import repository as profiles_repo
from app.modules.users.models import User
from app.services import wallet_service
from app.services.xp_service import xp_progress
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/economy", tags=["economy"])


@router.get("/wallet")
async def get_wallet(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    wallet = await wallet_service.get_wallet(db, current_user.id)
    return success(WalletDetail.model_validate(wallet).model_dump(mode="json"))


@router.get("/transactions")
async def list_transactions(
    transaction_type: WalletTransactionType | None = Query(
        default=None, alias="type"
    ),
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    transactions, total = await wallet_service.get_transactions(
        db,
        user_id=current_user.id,
        transaction_type=transaction_type,
        page=page,
    )
    items = [
        WalletTransactionRead.model_validate(transaction).model_dump(mode="json")
        for transaction in transactions
    ]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/progress")
async def get_progress(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await profiles_repo.get_profile(db, current_user.id)
    if profile is None:
        raise NotFoundError("Profile not found")

    progress = xp_progress(
        profile.xp,
        coefficient=settings.xp_level_coefficient,
        max_level=settings.max_level,
    )
    data = XpProgressRead(
        level=progress.level,
        xp=progress.xp,
        current_level_xp=progress.current_level_xp,
        next_level_xp=progress.next_level_xp,
        xp_to_next_level=progress.xp_to_next_level,
        progress_percent=progress.progress_percent,
        max_level=settings.max_level,
    )
    return success(data.model_dump(mode="json"))
