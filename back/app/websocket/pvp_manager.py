from typing import Any
from uuid import UUID

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.rooms: dict[str, dict[UUID, WebSocket]] = {}

    async def connect(
        self, room_id: str, user_id: UUID, websocket: WebSocket
    ) -> None:
        await websocket.accept()
        self.rooms.setdefault(room_id, {})[user_id] = websocket

    def disconnect(self, room_id: str, user_id: UUID) -> None:
        room = self.rooms.get(room_id)
        if room is None:
            return
        room.pop(user_id, None)
        if not room:
            self.rooms.pop(room_id, None)

    def is_connected(self, room_id: str, user_id: UUID) -> bool:
        return user_id in self.rooms.get(room_id, {})

    async def send_to_user(
        self, room_id: str, user_id: UUID, payload: dict[str, Any]
    ) -> None:
        websocket = self.rooms.get(room_id, {}).get(user_id)
        if websocket is None:
            return
        try:
            await websocket.send_json(payload)
        except Exception:
            self.disconnect(room_id, user_id)

    async def broadcast(
        self,
        room_id: str,
        payload: dict[str, Any],
        *,
        exclude_user: UUID | None = None,
    ) -> None:
        for user_id, websocket in list(self.rooms.get(room_id, {}).items()):
            if exclude_user is not None and user_id == exclude_user:
                continue
            try:
                await websocket.send_json(payload)
            except Exception:
                self.disconnect(room_id, user_id)


manager = ConnectionManager()
