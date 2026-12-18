from collections import defaultdict
from typing import Dict, Set
from fastapi import WebSocket


class EventConnectionManager:
    """Event-isolated WebSocket connection manager."""

    def __init__(self):
        # event_id -> {guest_id -> set(WebSocket)}
        self._guest_sockets: Dict[int, Dict[int, Set[WebSocket]]] = defaultdict(lambda: defaultdict(set))
        # event_id -> set(WebSocket)
        self._organizer_sockets: Dict[int, Set[WebSocket]] = defaultdict(set)

    async def connect_guest(self, event_id: int, guest_id: int, websocket: WebSocket):
        await websocket.accept()
        self._guest_sockets[event_id][guest_id].add(websocket)

    def disconnect_guest(self, event_id: int, guest_id: int, websocket: WebSocket):
        sockets = self._guest_sockets.get(event_id, {}).get(guest_id)
        if sockets and websocket in sockets:
            sockets.remove(websocket)
            if not sockets:
                del self._guest_sockets[event_id][guest_id]

    async def connect_organizer(self, event_id: int, websocket: WebSocket):
        await websocket.accept()
        self._organizer_sockets[event_id].add(websocket)

    def disconnect_organizer(self, event_id: int, websocket: WebSocket):
        sockets = self._organizer_sockets.get(event_id)
        if sockets and websocket in sockets:
            sockets.remove(websocket)

    def is_guest_online(self, event_id: int, guest_id: int) -> bool:
        return bool(self._guest_sockets.get(event_id, {}).get(guest_id))

    def online_guest_count(self, event_id: int) -> int:
        return len(self._guest_sockets.get(event_id, {}))

    async def send_to_guest(self, event_id: int, guest_id: int, payload: dict) -> bool:
        sockets = list(self._guest_sockets.get(event_id, {}).get(guest_id, set()))
        if not sockets:
            return False
        delivered = False
        dead = []
        for ws in sockets:
            try:
                await ws.send_json(payload)
                delivered = True
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_guest(event_id, guest_id, ws)
        return delivered

    async def broadcast_to_organizers(self, event_id: int, payload: dict):
        sockets = list(self._organizer_sockets.get(event_id, set()))
        dead = []
        for ws in sockets:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_organizer(event_id, ws)


ws_manager = EventConnectionManager()
