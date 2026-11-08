from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.games.models import (
    GameResult,
    GameSession,
    GameType,
)
from app.modules.games.schemas import DraftHistoryItem, MatchHistoryItem
from app.modules.pvp.models import PvpMatch, PvpMatchPlayer
from app.modules.users.models import User
from app.utils.pagination import PageParams


async def list_match_history(
    db: AsyncSession,
    *,
    user_id: UUID,
    page: PageParams,
    game_code: str | None = None,
    source: str | None = None,
) -> tuple[list[MatchHistoryItem], int]:
    game_names = {
        code: name
        for code, name in (
            await db.execute(select(GameType.code, GameType.name))
        ).all()
    }
    items: list[MatchHistoryItem] = []
    total = 0

    if source is None or source == "solo":
        conditions = [GameResult.user_id == user_id]
        if game_code is not None:
            conditions.append(GameType.code == game_code)

        total += int(
            await db.scalar(
                select(func.count())
                .select_from(GameResult)
                .join(
                    GameSession,
                    GameResult.session_id == GameSession.id,
                )
                .join(
                    GameType,
                    GameResult.game_type_id == GameType.id,
                )
                .where(*conditions)
            )
            or 0
        )
        limit = page.offset + page.limit if source is None else page.limit
        offset = 0 if source is None else page.offset
        solo_rows = (
            await db.execute(
                select(GameResult, GameSession, GameType)
                .join(
                    GameSession,
                    GameResult.session_id == GameSession.id,
                )
                .join(
                    GameType,
                    GameResult.game_type_id == GameType.id,
                )
                .where(*conditions)
                .order_by(
                    func.coalesce(
                        GameSession.completed_at, GameResult.created_at
                    ).desc(),
                    GameResult.id,
                )
                .offset(offset)
                .limit(limit)
            )
        ).all()
        items.extend(
            MatchHistoryItem(
                id=result.session_id,
                source="solo",
                game_code=game_type.code,
                game_name=game_type.name,
                score=result.score,
                coins_earned=result.coins_earned,
                xp_earned=result.xp_earned,
                duration_seconds=session.duration_seconds,
                played_at=session.completed_at or result.created_at,
                mode=session.mode,
            )
            for result, session, game_type in solo_rows
        )

    if source is None or source == "pvp":
        conditions = [
            PvpMatchPlayer.user_id == user_id,
            PvpMatch.status == "FINISHED",
        ]
        if game_code is not None:
            conditions.append(PvpMatch.game_code == game_code)

        total += int(
            await db.scalar(
                select(func.count())
                .select_from(PvpMatchPlayer)
                .join(
                    PvpMatch,
                    PvpMatchPlayer.match_id == PvpMatch.id,
                )
                .where(*conditions)
            )
            or 0
        )
        limit = page.offset + page.limit if source is None else page.limit
        offset = 0 if source is None else page.offset
        pvp_rows = (
            await db.execute(
                select(PvpMatch, PvpMatchPlayer)
                .join(
                    PvpMatchPlayer,
                    PvpMatchPlayer.match_id == PvpMatch.id,
                )
                .where(*conditions)
                .order_by(
                    PvpMatch.finished_at.desc(), PvpMatch.id
                )
                .offset(offset)
                .limit(limit)
            )
        ).all()
        match_ids = [match.id for match, _ in pvp_rows]
        opponents: dict[UUID, str] = {}
        if match_ids:
            other_rows = (
                await db.execute(
                    select(PvpMatchPlayer.match_id, User.username)
                    .join(User, PvpMatchPlayer.user_id == User.id)
                    .where(
                        PvpMatchPlayer.match_id.in_(match_ids),
                        PvpMatchPlayer.user_id != user_id,
                    )
                )
            ).all()
            opponents = {
                match_id: username
                for match_id, username in other_rows
            }

        items.extend(
            MatchHistoryItem(
                id=match.id,
                source="pvp",
                game_code=match.game_code,
                game_name=game_names.get(
                    match.game_code, match.game_code
                ),
                score=player.score,
                coins_earned=0,
                xp_earned=0,
                duration_seconds=None,
                result=player.result,
                rating_delta=player.rating_delta,
                opponent_username=opponents.get(match.id),
                played_at=match.finished_at or match.started_at,
                mode="pvp",
            )
            for match, player in pvp_rows
        )

    items.sort(key=lambda item: item.played_at, reverse=True)
    start = 0 if source is not None else page.offset
    return items[start : start + page.limit], total


async def list_draft_history(
    db: AsyncSession,
    *,
    user_id: UUID,
    page: PageParams,
) -> tuple[list[DraftHistoryItem], int]:
    conditions = [
        GameResult.user_id == user_id,
        GameType.code == "draft",
    ]
    total = int(
        await db.scalar(
            select(func.count())
            .select_from(GameResult)
            .join(GameSession, GameResult.session_id == GameSession.id)
            .join(GameType, GameResult.game_type_id == GameType.id)
            .where(*conditions)
        )
        or 0
    )
    rows = (
        await db.execute(
            select(GameResult, GameSession)
            .join(GameSession, GameResult.session_id == GameSession.id)
            .join(GameType, GameResult.game_type_id == GameType.id)
            .where(*conditions)
            .order_by(
                func.coalesce(
                    GameSession.completed_at, GameResult.created_at
                ).desc(),
                GameResult.id,
            )
            .offset(page.offset)
            .limit(page.limit)
        )
    ).all()
    return (
        [
            DraftHistoryItem(
                session_id=result.session_id,
                mode=session.mode,
                score=result.score,
                coins_earned=result.coins_earned,
                xp_earned=result.xp_earned,
                completed_at=session.completed_at or result.created_at,
                result_data=result.result_data,
            )
            for result, session in rows
        ],
        total,
    )
