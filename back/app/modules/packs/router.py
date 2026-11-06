from uuid import UUID

from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.packs import service
from app.modules.users.models import User
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/packs", tags=["packs"])
history_router = APIRouter(prefix="/users/me/packs", tags=["packs"])


@router.get("")
async def list_packs(
    page: PageParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
):
    packs, total = await service.list_packs(db, page)
    items = [pack.model_dump(mode="json") for pack in packs]
    return success(items, build_meta(page.page, page.limit, total))


@router.get("/{pack_id}")
async def get_pack(
    pack_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    pack = await service.get_pack_detail(db, pack_id)
    return success(pack.model_dump(mode="json"))


@router.post("/{pack_id}/open")
async def open_pack(
    pack_id: UUID,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=8,
        max_length=120,
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    opening = await service.open_pack(
        db,
        user_id=current_user.id,
        pack_id=pack_id,
        idempotency_key=idempotency_key,
    )
    return success(opening.model_dump(mode="json"))


@history_router.get("/history")
async def list_history(
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    openings, total = await service.list_history(
        db, user_id=current_user.id, page=page
    )
    items = [opening.model_dump(mode="json") for opening in openings]
    return success(items, build_meta(page.page, page.limit, total))
