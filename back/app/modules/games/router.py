from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.games import history, service
from app.modules.games.schemas import (
    GameActionRequest,
    GameCompleteRequest,
    GameStartRequest,
)
from app.modules.users.models import User
from app.utils.pagination import PageParams, build_meta, pagination_params

router = APIRouter(prefix="/games", tags=["games"])


@router.get("")
async def list_games(db: AsyncSession = Depends(get_db)):
    games = await service.list_games(db)
    return success([game.model_dump(mode="json") for game in games])


@router.get("/history")
async def match_history(
    game_code: str | None = Query(default=None, max_length=32),
    source: Literal["solo", "pvp"] | None = Query(default=None),
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await history.list_match_history(
        db,
        user_id=current_user.id,
        page=page,
        game_code=game_code,
        source=source,
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.get("/draft/config")
async def draft_config():
    return success(service.draft_public_config())


@router.get("/draft/challenges")
async def draft_challenges():
    return success(
        [
            challenge.model_dump(mode="json")
            for challenge in service.list_draft_challenges()
        ]
    )


@router.get("/draft/history")
async def draft_history(
    page: PageParams = Depends(pagination_params),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await history.list_draft_history(
        db, user_id=current_user.id, page=page
    )
    return success(
        [item.model_dump(mode="json") for item in items],
        build_meta(page.page, page.limit, total),
    )


@router.post("/{game_code}/start", status_code=status.HTTP_201_CREATED)
async def start_game(
    game_code: str,
    payload: GameStartRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await service.start_session(
        db,
        current_user.id,
        game_code,
        payload.mode if payload else None,
        payload.formation if payload else None,
        payload.difficulty if payload else None,
        payload.challenge if payload else None,
    )
    return success(session.model_dump(mode="json"))


@router.post("/sessions/{session_id}/action")
async def game_action(
    session_id: UUID,
    payload: GameActionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    response = await service.handle_action(
        db, current_user.id, session_id, payload
    )
    return success(response.model_dump(mode="json"))


@router.post("/sessions/{session_id}/complete")
async def complete_game(
    session_id: UUID,
    payload: GameCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await service.complete_session(
        db, current_user.id, session_id, payload
    )
    return success(result.model_dump(mode="json"))
