from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.economy.schemas import WalletRead
from app.modules.profiles.schemas import ProfileRead
from app.modules.users import service
from app.modules.users.models import User
from app.modules.users.schemas import (
    MeData,
    UserRead,
    UserSettingsRead,
    UserSettingsUpdate,
    UserUpdateRequest,
)

router = APIRouter(prefix="/users", tags=["users"])


def _me_data(user: User, profile, wallet) -> MeData:
    return MeData(
        user=UserRead.model_validate(user),
        profile=ProfileRead.model_validate(profile) if profile else None,
        wallet=WalletRead.model_validate(wallet) if wallet else None,
    )


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user, profile, wallet = await service.get_me(db, current_user.id)
    return success(_me_data(user, profile, wallet).model_dump(mode="json"))


@router.patch("/me")
async def update_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user, profile, wallet = await service.update_me(db, current_user, payload)
    return success(_me_data(user, profile, wallet).model_dump(mode="json"))


@router.get("/me/settings")
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    settings_obj = await service.get_settings(db, current_user.id)
    data = UserSettingsRead.model_validate(settings_obj)
    return success(data.model_dump(mode="json"))


@router.patch("/me/settings")
async def update_settings(
    payload: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    settings_obj = await service.update_settings(db, current_user.id, payload)
    data = UserSettingsRead.model_validate(settings_obj)
    return success(data.model_dump(mode="json"))


@router.get("/by-username/{username}/profile")
async def get_public_profile_by_username(
    username: str,
    db: AsyncSession = Depends(get_db),
):
    profile = await service.get_public_profile_by_username(
        db, username
    )
    return success(profile.model_dump(mode="json"))


@router.get("/by-username/{username}/statistics")
async def get_statistics_by_username(
    username: str,
    db: AsyncSession = Depends(get_db),
):
    statistics = await service.get_statistics_by_username(
        db, username
    )
    return success(statistics.model_dump(mode="json"))


@router.get("/{user_id}/profile")
async def get_public_profile(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    profile = await service.get_public_profile(db, user_id)
    return success(profile.model_dump(mode="json"))


@router.get("/{user_id}/statistics")
async def get_statistics(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    statistics = await service.get_statistics(db, user_id)
    return success(statistics.model_dump(mode="json"))
