from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success
from app.modules.auth.dependencies import get_current_user
from app.modules.squads import service
from app.modules.squads.schemas import (
    MessageData,
    SquadCreateRequest,
    SquadPlayersReplaceRequest,
    SquadSlotUpdateRequest,
    SquadUpdateRequest,
)
from app.modules.users.models import User

router = APIRouter(prefix="/users/me/squads", tags=["squads"])
formations_router = APIRouter(prefix="/formations", tags=["squads"])


@router.get("")
async def list_squads(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squads = await service.list_squads(db, current_user.id)
    return success([squad.model_dump(mode="json") for squad in squads])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_squad(
    payload: SquadCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squad = await service.create_squad(db, current_user.id, payload)
    return success(squad.model_dump(mode="json"))


@router.get("/{squad_id}")
async def get_squad(
    squad_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squad = await service.get_squad_detail(db, current_user.id, squad_id)
    return success(squad.model_dump(mode="json"))


@router.patch("/{squad_id}")
async def update_squad(
    squad_id: UUID,
    payload: SquadUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squad = await service.update_squad(
        db, current_user.id, squad_id, payload
    )
    return success(squad.model_dump(mode="json"))


@router.delete("/{squad_id}")
async def delete_squad(
    squad_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await service.delete_squad(db, current_user.id, squad_id)
    return success(MessageData(message="Squad deleted").model_dump(mode="json"))


@router.put("/{squad_id}/players")
async def replace_players(
    squad_id: UUID,
    payload: SquadPlayersReplaceRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squad = await service.replace_players(
        db, current_user.id, squad_id, payload
    )
    return success(squad.model_dump(mode="json"))


@router.patch("/{squad_id}/players/{slot_id}")
async def update_slot(
    squad_id: UUID,
    slot_id: str,
    payload: SquadSlotUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    squad = await service.update_slot(
        db,
        current_user.id,
        squad_id,
        slot_id,
        payload.user_card_id,
    )
    return success(squad.model_dump(mode="json"))


@router.get("/{squad_id}/rating")
async def get_rating(
    squad_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rating = await service.get_rating(db, current_user.id, squad_id)
    return success(rating.model_dump(mode="json"))


@formations_router.get("")
async def list_formations():
    formations = service.list_formations()
    return success(
        [formation.model_dump(mode="json") for formation in formations]
    )
