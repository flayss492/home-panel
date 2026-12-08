import asyncio
import json
from collections import defaultdict

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect


class ShoppingWSHub:
    def __init__(self) -> None:
        self._rooms: dict[int, set[WebSocket]] = defaultdict(set)
        self._inbox: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, list_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._rooms[list_id].add(websocket)

    async def disconnect(self, list_id: int, websocket: WebSocket) -> None:
        async with self._lock:
            room = self._rooms.get(list_id)
            if not room:
                return
            room.discard(websocket)
            if not room:
                del self._rooms[list_id]

    async def connect_inbox(self, chat_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._inbox[chat_id].add(websocket)

    async def disconnect_inbox(self, chat_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            room = self._inbox.get(chat_id)
            if not room:
                return
            room.discard(websocket)
            if not room:
                del self._inbox[chat_id]

    async def _send(self, sockets: list[WebSocket], payload: str, drop: list[WebSocket]) -> None:
        for ws in sockets:
            try:
                await ws.send_text(payload)
            except Exception:
                drop.append(ws)

    async def notify_list_updated(self, list_id: int) -> None:
        payload = json.dumps({"type": "list_updated", "list_id": list_id})
        async with self._lock:
            sockets = list(self._rooms.get(list_id, ()))
        dead: list[WebSocket] = []
        await self._send(sockets, payload, dead)
        for ws in dead:
            await self.disconnect(list_id, ws)

    async def notify_lists_changed(self, chat_id: str) -> None:
        payload = json.dumps({"type": "lists_changed"})
        async with self._lock:
            sockets = list(self._inbox.get(chat_id, ()))
        dead: list[WebSocket] = []
        await self._send(sockets, payload, dead)
        for ws in dead:
            await self.disconnect_inbox(chat_id, ws)


shopping_ws = ShoppingWSHub()


async def ws_listen_loop(websocket: WebSocket) -> None:
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass