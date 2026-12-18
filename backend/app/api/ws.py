from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError, jwt

from app.config import get_settings
from app.database.session import SessionLocal
from app.models.entities import Event, Guest, Organizer
from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSockets"])
settings = get_settings()


def _verify_ws_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        return None


@router.websocket("/ws/guest/{event_id}")
async def guest_websocket(
    websocket: WebSocket,
    event_id: int,
    token: str = Query(...),
):
    payload = _verify_ws_token(token)
    if not payload or payload.get("role") != "GUEST" or int(payload.get("event_id", -1)) != event_id:
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        guest = (
            db.query(Guest)
            .filter(
                Guest.id == int(payload["sub"]),
                Guest.event_id == event_id,
                Guest.access_token_id == payload.get("access_token_id"),
            )
            .first()
        )
        if not guest:
            await websocket.close(code=4401)
            return
        guest_id = guest.id
    finally:
        db.close()

    await ws_manager.connect_guest(event_id, guest_id, websocket)
    try:
        await websocket.send_json({"type": "CONNECTED", "event_id": event_id, "guest_id": guest_id})
        while True:
            # Broadcast channel is organizer-only; guests only send lightweight ping/pong heartbeats
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_guest(event_id, guest_id, websocket)
    except Exception:
        ws_manager.disconnect_guest(event_id, guest_id, websocket)


@router.websocket("/ws/organizer/{event_id}")
async def organizer_websocket(
    websocket: WebSocket,
    event_id: int,
    token: str = Query(...),
):
    payload = _verify_ws_token(token)
    if not payload or payload.get("role") != "ORGANIZER":
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        org = db.query(Organizer).filter(Organizer.id == int(payload["sub"])).first()
        ev = db.query(Event).filter(Event.id == event_id, Event.organizer_id == (org.id if org else -1)).first()
        if not org or not ev:
            await websocket.close(code=4403)
            return
    finally:
        db.close()

    await ws_manager.connect_organizer(event_id, websocket)
    try:
        await websocket.send_json({"type": "CONNECTED", "event_id": event_id})
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_organizer(event_id, websocket)
    except Exception:
        ws_manager.disconnect_organizer(event_id, websocket)
