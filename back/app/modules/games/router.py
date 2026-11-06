from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.games import service
from app.modules.games.schemas import (
    GameActionRequest,
    GameCompleteRequest,
    GameStartRequest,
)
from app.modules.users.models import User

router = APIRouter(prefix="/games", tags=["games"])


@router.get("")
async def list_games(db: AsyncSession = Depends(get_db)):
    games = await service.list_games(db)
    return success([game.model_dump(mode="json") for game in games])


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
