from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import Organizer, Guest, Event

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_organizer_token(organizer: Organizer) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(organizer.id),
        "role": "ORGANIZER",
        "organizer_code": organizer.organizer_code,
        "email": organizer.email,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def create_guest_token(guest: Guest, event: Event) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.guest_token_expire_days)
    payload = {
        "sub": str(guest.id),
        "role": "GUEST",
        "event_id": event.id,
        "event_code": event.event_code,
        "access_token_id": guest.access_token_id,
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_current_organizer(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Organizer:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_token(credentials.credentials)
    if payload.get("role") != "ORGANIZER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Organizer access required")
    organizer = db.query(Organizer).filter(Organizer.id == int(payload["sub"])).first()
    if not organizer or not organizer.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organizer account not found")
    return organizer


def get_current_guest(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Guest:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Guest authentication required")
    payload = decode_token(credentials.credentials)
    if payload.get("role") != "GUEST":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Guest access required")
    guest = (
        db.query(Guest)
        .filter(
            Guest.id == int(payload["sub"]),
            Guest.event_id == int(payload.get("event_id", -1)),
            Guest.access_token_id == payload.get("access_token_id"),
        )
        .first()
    )
    if not guest:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Guest session not valid")
    return guest


def get_current_actor(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_token(credentials.credentials)
    role = payload.get("role")
    if role == "ORGANIZER":
        organizer = db.query(Organizer).filter(Organizer.id == int(payload["sub"])).first()
        if not organizer:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Organizer not found")
        return {"role": "ORGANIZER", "organizer": organizer}
    if role == "GUEST":
        guest = (
            db.query(Guest)
            .filter(
                Guest.id == int(payload["sub"]),
                Guest.access_token_id == payload.get("access_token_id"),
            )
            .first()
        )
        if not guest:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Guest not found")
        return {"role": "GUEST", "guest": guest}
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unsupported role")


def assert_organizer_owns_event(db: Session, organizer: Organizer, event_id: int) -> Event:
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if event.organizer_id != organizer.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this event",
        )
    return event
