from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.pvp import service
from app.modules.pvp.schemas import (
    PvpQuickMatchRequest,
    PvpRoomCreateRequest,
    PvpRoomJoinRequest,
)
from app.modules.users.models import User
from app.services import pvp_matchmaking
from app.websocket.pvp_manager import manager

router = APIRouter(prefix="/pvp", tags=["pvp"])


@router.post("/quick-match")
async def quick_match(
    payload: PvpQuickMatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await pvp_matchmaking.quick_match(
        db, current_user.id, payload.game_code
    )
    return success(result.model_dump(mode="json"))


@router.get("/quick-match/status")
async def quick_match_status(
    game_code: str = Query(min_length=1, max_length=32),
    current_user: User = Depends(get_current_user),
):
    result = await pvp_matchmaking.quick_match_status(
        current_user.id, game_code
    )
    return success(result.model_dump(mode="json"))


@router.delete("/quick-match")
async def cancel_quick_match(
    game_code: str = Query(min_length=1, max_length=32),
    current_user: User = Depends(get_current_user),
):
    result = await pvp_matchmaking.cancel_quick_match(
        current_user.id, game_code
    )
    return success(result.model_dump(mode="json"))


@router.post("/rooms")
async def create_room(
    payload: PvpRoomCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await service.create_room(
        db, current_user.id, payload.game_code
    )
    return success(room.model_dump(mode="json"))


@router.post("/rooms/join")
async def join_room(
    payload: PvpRoomJoinRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await service.join_room(db, current_user.id, payload.code)
    return success(room.model_dump(mode="json"))


@router.get("/rooms/{room_id}")
async def get_room(
    room_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room = await service.get_room_detail(db, current_user.id, room_id)
    return success(room.model_dump(mode="json"))


@router.post("/rooms/{room_id}/ready")
async def ready_room(
    room_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    room, events = await service.set_ready(
        db, current_user.id, room_id
    )
    for event in events:
        await manager.broadcast(str(room_id), event)
    return success(room.model_dump(mode="json"))


@router.post("/rooms/{room_id}/leave")
async def leave_room(
    room_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await service.leave_room(db, current_user.id, room_id)
    return success({"message": "Left the room"})


@router.post("/rooms/{room_id}/timeout")
async def round_timeout(
    room_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await service.resolve_timeout(
        db, current_user.id, room_id
    )
    for event in result.events:
        await manager.broadcast(str(room_id), event)
    return success(result.model_dump(mode="json"))


@router.get("/matches/{match_id}")
async def get_match(
    match_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    match = await service.get_match_detail(
        db, current_user.id, match_id
    )
    return success(match)


@router.get("/matches/{match_id}/result")
async def get_match_result(
    match_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await service.get_match_result(
        db, current_user.id, match_id
    )
    return success(result)
