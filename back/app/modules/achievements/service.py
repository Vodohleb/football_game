from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    AchievementConditionType,
    WalletTransactionType,
)
from app.core.logging import get_logger
from app.modules.achievements import repository as repo
from app.modules.achievements.models import Achievement, UserAchievement
from app.modules.achievements.schemas import (
    AchievementProgressRead,
    AchievementRead,
    UserAchievementRead,
)
from app.modules.games.models import GameResult
from app.modules.packs.models import PackOpening
from app.modules.pvp.models import PvpMatch, PvpMatchPlayer
from app.services import reward_service, wallet_service

logger = get_logger(__name__)


async def _metric(
    db: AsyncSession, user_id: UUID, condition_type: str
) -> int:
    if condition_type == AchievementConditionType.GAMES_PLAYED.value:
        single_player = await db.scalar(
            select(func.count())
            .select_from(GameResult)
            .where(GameResult.user_id == user_id)
        )
        pvp_matches = await db.scalar(
            select(func.count())
            .select_from(PvpMatchPlayer)
            .join(PvpMatch, PvpMatchPlayer.match_id == PvpMatch.id)
            .where(
                PvpMatchPlayer.user_id == user_id,
                PvpMatch.status == "FINISHED",
            )
        )
        return int(single_player or 0) + int(pvp_matches or 0)

    if condition_type == AchievementConditionType.PVP_WINS.value:
        return int(
            await db.scalar(
                select(func.count())
                .select_from(PvpMatchPlayer)
                .join(
                    PvpMatch, PvpMatchPlayer.match_id == PvpMatch.id
                )
                .where(
                    PvpMatchPlayer.user_id == user_id,
                    PvpMatchPlayer.result == "WIN",
                    PvpMatch.status == "FINISHED",
                )
            )
            or 0
        )

    if condition_type == AchievementConditionType.SCORE_POINTS.value:
        single_score = await db.scalar(
            select(func.coalesce(func.sum(GameResult.score), 0)).where(
                GameResult.user_id == user_id
            )
        )
        pvp_score = await db.scalar(
            select(
                func.coalesce(func.sum(PvpMatchPlayer.score), 0)
            )
            .select_from(PvpMatchPlayer)
            .join(PvpMatch, PvpMatchPlayer.match_id == PvpMatch.id)
            .where(
                PvpMatchPlayer.user_id == user_id,
                PvpMatch.status == "FINISHED",
            )
        )
        return int(single_score or 0) + int(pvp_score or 0)

    if condition_type == AchievementConditionType.PACKS_OPENED.value:
        return int(
            await db.scalar(
                select(func.count())
                .select_from(PackOpening)
                .where(PackOpening.user_id == user_id)
            )
            or 0
        )

    return 0


async def evaluate(
    db: AsyncSession, user_id: UUID
) -> list[Achievement]:
    achievements = await repo.list_active_achievements(db)
    unlocked = await repo.get_unlocked_ids(db, user_id)
    metrics: dict[str, int] = {}
    newly_unlocked: list[Achievement] = []

    for achievement in achievements:
        if achievement.id in unlocked:
            continue
        if achievement.condition_type not in metrics:
            metrics[achievement.condition_type] = await _metric(
                db, user_id, achievement.condition_type
            )
        if (
            metrics[achievement.condition_type]
            < achievement.condition_value
        ):
            continue

        db.add(
            UserAchievement(
                user_id=user_id,
                achievement_id=achievement.id,
            )
        )
        idempotency_key = f"achievement:{achievement.id}"
        if achievement.reward_coins > 0:
            await wallet_service.process_transaction(
                db,
                user_id=user_id,
                amount=achievement.reward_coins,
                transaction_type=WalletTransactionType.ACHIEVEMENT_REWARD,
                reference_id=achievement.id,
                idempotency_key=idempotency_key,
                description=f"Achievement reward: {achievement.title}",
            )
        if achievement.reward_xp > 0:
            await reward_service.grant_xp(
                db,
                user_id,
                achievement.reward_xp,
                reference_id=achievement.id,
                idempotency_key=idempotency_key,
                description=f"Achievement reward: {achievement.title}",
            )
        logger.info(
            "achievement_unlocked",
            user_id=str(user_id),
            achievement_code=achievement.code,
            coins=achievement.reward_coins,
            xp=achievement.reward_xp,
        )
        newly_unlocked.append(achievement)

    await db.flush()
    return newly_unlocked


async def list_achievements(
    db: AsyncSession,
) -> list[AchievementRead]:
    achievements = await repo.list_active_achievements(db)
    return [
        AchievementRead(
            code=achievement.code,
            title=achievement.title,
            description=achievement.description,
            icon_url=achievement.icon_url,
            condition_type=achievement.condition_type,
            condition_value=achievement.condition_value,
            reward_coins=achievement.reward_coins,
            reward_xp=achievement.reward_xp,
        )
        for achievement in achievements
    ]


def _user_item(
    user_achievement: UserAchievement, achievement: Achievement
) -> UserAchievementRead:
    return UserAchievementRead(
        code=achievement.code,
        title=achievement.title,
        description=achievement.description,
        icon_url=achievement.icon_url,
        unlocked_at=user_achievement.unlocked_at,
        reward_coins=achievement.reward_coins,
        reward_xp=achievement.reward_xp,
    )


async def get_my_achievements(
    db: AsyncSession, user_id: UUID
) -> list[dict]:
    await evaluate(db, user_id)
    await db.commit()
    rows = await repo.list_user_achievements(db, user_id)
    return [
        _user_item(user_achievement, achievement).model_dump(
            mode="json"
        )
        for user_achievement, achievement in rows
    ]


async def get_my_achievement_progress(
    db: AsyncSession, user_id: UUID
) -> list[dict]:
    await evaluate(db, user_id)
    await db.commit()

    achievements = await repo.list_active_achievements(db)
    unlocked_rows = await repo.list_user_achievements(db, user_id)
    unlocked_at = {
        achievement.code: user_achievement.unlocked_at
        for user_achievement, achievement in unlocked_rows
    }

    metrics: dict[str, int] = {}
    items: list[AchievementProgressRead] = []
    for achievement in achievements:
        if achievement.condition_type not in metrics:
            metrics[achievement.condition_type] = await _metric(
                db, user_id, achievement.condition_type
            )
        metric = metrics[achievement.condition_type]
        target = max(1, achievement.condition_value)
        current = min(metric, target)
        items.append(
            AchievementProgressRead(
                code=achievement.code,
                current_value=current,
                target_value=target,
                progress_percent=round(min(100.0, metric / target * 100), 1),
                unlocked=achievement.code in unlocked_at,
                unlocked_at=unlocked_at.get(achievement.code),
            )
        )
    return [item.model_dump(mode="json") for item in items]


async def get_user_achievements(
    db: AsyncSession, user_id: UUID
) -> list[dict]:
    rows = await repo.list_user_achievements(db, user_id)
    return [
        _user_item(user_achievement, achievement).model_dump(
            mode="json"
        )
        for user_achievement, achievement in rows
    ]
