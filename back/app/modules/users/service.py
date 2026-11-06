from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.modules.achievements import repository as achievements_repo
from app.modules.economy.models import Wallet
from app.modules.profiles.models import Profile
from app.modules.ratings import repository as ratings_repo
from app.modules.users import repository as repo
from app.modules.users.models import User, UserSettings
from app.modules.users.schemas import (
    AchievementSummary,
    GameStatistics,
    OverallStatistics,
    PublicProfile,
    UserSettingsUpdate,
    UserStatistics,
    UserUpdateRequest,
)


def _win_rate(wins: int, total_games: int) -> float:
    if total_games <= 0:
        return 0.0
    return round((wins / total_games) * 100, 2)


async def get_me(
    db: AsyncSession, user_id: UUID
) -> tuple[User, Profile | None, Wallet | None]:
    user = await repo.get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")

    profile = await repo.get_profile(db, user_id)
    wallet = await repo.get_wallet(db, user_id)
    return user, profile, wallet


async def update_me(
    db: AsyncSession, user: User, payload: UserUpdateRequest
) -> tuple[User, Profile, Wallet | None]:
    updated_fields = payload.model_fields_set
    if not updated_fields:
        raise BadRequestError("No fields to update")

    if "username" in updated_fields:
        new_username = payload.username
        if new_username is None:
            raise BadRequestError("Username cannot be empty")
        if new_username != user.username:
            existing = await repo.get_user_by_username(db, new_username)
            if existing is not None and existing.id != user.id:
                raise ConflictError("Username is already taken")
            user.username = new_username

    profile = await repo.get_profile(db, user.id)
    if profile is None:
        profile = Profile(user_id=user.id, display_name=user.username)
        db.add(profile)
        await db.flush()

    if "display_name" in updated_fields:
        profile.display_name = payload.display_name
    if "avatar_url" in updated_fields:
        profile.avatar_url = (
            str(payload.avatar_url) if payload.avatar_url is not None else None
        )

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ConflictError("Username is already taken") from exc

    await db.refresh(user)
    await db.refresh(profile)
    wallet = await repo.get_wallet(db, user.id)
    return user, profile, wallet


async def get_public_profile(db: AsyncSession, user_id: UUID) -> PublicProfile:
    user = await repo.get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")

    profile = await repo.get_profile(db, user_id)
    total_games = profile.total_games if profile else 0
    wins = profile.wins if profile else 0
    losses = profile.losses if profile else 0
    global_rating = await ratings_repo.get_user_rating(db, user_id, None)

    return PublicProfile(
        username=user.username,
        display_name=profile.display_name if profile else None,
        avatar_url=profile.avatar_url if profile else None,
        level=profile.level if profile else 1,
        total_games=total_games,
        wins=wins,
        losses=losses,
        win_rate=_win_rate(wins, total_games),
        achievements_count=0,
        overall_rating=(
            global_rating.rating
            if global_rating
            else settings.default_rating
        ),
    )


async def get_statistics(db: AsyncSession, user_id: UUID) -> UserStatistics:
    user = await repo.get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")

    profile = await repo.get_profile(db, user_id)
    total_games = profile.total_games if profile else 0
    wins = profile.wins if profile else 0
    losses = profile.losses if profile else 0
    global_rating = await ratings_repo.get_user_rating(db, user_id, None)
    game_ratings = await ratings_repo.list_user_game_ratings(db, user_id)
    achievement_rows = await achievements_repo.list_user_achievements(
        db, user_id
    )

    return UserStatistics(
        username=user.username,
        overall=OverallStatistics(
            total_games=total_games,
            wins=wins,
            losses=losses,
            win_rate=_win_rate(wins, total_games),
            level=profile.level if profile else 1,
            xp=profile.xp if profile else 0,
        ),
        overall_rating=(
            global_rating.rating
            if global_rating
            else settings.default_rating
        ),
        games=[
            GameStatistics(
                game_code=game_type.code,
                games_played=rating.matches_played,
                wins=rating.wins,
                losses=rating.losses,
                rating=rating.rating,
            )
            for rating, game_type in game_ratings
        ],
        achievements=[
            AchievementSummary(
                code=achievement.code,
                title=achievement.title,
                unlocked_at=user_achievement.unlocked_at,
            )
            for user_achievement, achievement in achievement_rows
        ],
    )


async def get_settings(db: AsyncSession, user_id: UUID) -> UserSettings:
    settings_obj = await repo.get_settings(db, user_id)
    if settings_obj is not None:
        return settings_obj

    settings_obj = UserSettings(user_id=user_id)
    db.add(settings_obj)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await repo.get_settings(db, user_id)
        if existing is None:
            raise ConflictError("Could not create user settings") from None
        return existing

    await db.refresh(settings_obj)
    return settings_obj


async def update_settings(
    db: AsyncSession, user_id: UUID, payload: UserSettingsUpdate
) -> UserSettings:
    if not payload.model_fields_set:
        raise BadRequestError("No fields to update")

    settings_obj = await get_settings(db, user_id)
    for field in payload.model_fields_set:
        setattr(settings_obj, field, getattr(payload, field))

    await db.commit()
    await db.refresh(settings_obj)
    return settings_obj
