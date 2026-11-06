from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.constants import AccountStatus, TokenType
from app.core.database import SessionFactory
from app.core.security import InvalidTokenError, decode_token
from app.modules.pvp import repository as pvp_repo
from app.modules.pvp import service as pvp_service
from app.modules.users.models import User
from app.websocket.pvp_manager import manager

router = APIRouter()


@router.websocket("/ws/pvp/{room_id}")
async def pvp_websocket(
    websocket: WebSocket,
    room_id: UUID,
    token: str = Query(default=""),
) -> None:
    if not token:
        await websocket.close(code=4401)
        return

    try:
        payload = decode_token(token, TokenType.ACCESS)
        user_id = UUID(str(payload.get("sub")))
    except (InvalidTokenError, ValueError, TypeError):
        await websocket.close(code=4401)
        return

    async with SessionFactory() as db:
        user = await db.get(User, user_id)
        if user is None or user.status != AccountStatus.ACTIVE.value:
            await websocket.close(code=4403)
            return

        room = await pvp_repo.get_room(db, room_id)
        member = (
            await pvp_repo.get_member(db, room_id, user_id)
            if room is not None
            else None
        )
        if room is None or member is None or member.status == "LEFT":
            await websocket.close(code=4404)
            return

        room_key = str(room_id)
        reconnected = manager.is_connected(room_key, user_id)
        await manager.connect(room_key, user_id, websocket)

        await manager.send_to_user(
            room_key,
            user_id,
            {
                "type": "room_state",
                "data": (
                    await pvp_service.get_room_detail(
                        db, user_id, room_id
                    )
                ).model_dump(mode="json"),
            },
        )
        await manager.broadcast(
            room_key,
            {
                "type": "player_connected",
                "data": {
                    "username": user.username,
                    "reconnected": reconnected,
                },
            },
            exclude_user=user_id,
        )

        try:
            while True:
                message = await websocket.receive_json()
                message_type = message.get("type")

                if message_type == "ping":
                    await manager.send_to_user(
                        room_key, user_id, {"type": "pong"}
                    )
                    continue

                if message_type == "state":
                    detail = await pvp_service.get_room_detail(
                        db, user_id, room_id
                    )
                    await manager.send_to_user(
                        room_key,
                        user_id,
                        {
                            "type": "room_state",
                            "data": detail.model_dump(mode="json"),
                        },
                    )
                    continue

                if message_type == "submit":
                    result = await pvp_service.submit_action(
                        db,
                        user_id,
                        room_id,
                        message.get("payload") or {},
                    )
                    for event in result.events:
                        await manager.broadcast(room_key, event)
                    if result.state is not None:
                        await manager.send_to_user(
                            room_key,
                            user_id,
                            {"type": "state", "data": result.state},
                        )
                    continue

                if message_type == "timeout":
                    result = await pvp_service.resolve_timeout(
                        db, user_id, room_id
                    )
                    for event in result.events:
                        await manager.broadcast(room_key, event)
                    if result.state is not None:
                        await manager.send_to_user(
                            room_key,
                            user_id,
                            {"type": "state", "data": result.state},
                        )
                    continue

                await manager.send_to_user(
                    room_key,
                    user_id,
                    {
                        "type": "error",
                        "data": {"message": "Unknown message type"},
                    },
                )
        except WebSocketDisconnect:
            manager.disconnect(room_key, user_id)
            await manager.broadcast(
                room_key,
                {
                    "type": "player_disconnected",
                    "data": {"username": user.username},
                },
            )
        except Exception:
            manager.disconnect(room_key, user_id)
            await websocket.close(code=1011)
