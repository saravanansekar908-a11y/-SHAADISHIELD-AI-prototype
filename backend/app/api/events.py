import io
import secrets
import qrcode
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import (
    Organizer,
    Event,
    Invitation,
    Guest,
    Seat,
    Announcement,
    Attendance,
)
from app.schemas.api_schemas import EventCreateRequest, EventUpdateRequest
from app.middleware.auth import get_current_organizer, assert_organizer_owns_event
from app.algorithms.seat_allocation import initialize_event_seating
from app.services.audit import log_audit
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/events", tags=["Events"])
settings = get_settings()


def _generate_event_code(db: Session) -> str:
    last = db.query(func.max(Event.id)).scalar() or 0
    num = 1001 + last
    code = f"EVT{num}"
    while db.query(Event).filter(Event.event_code == code).first():
        num += 1
        code = f"EVT{num}"
    return code


def serialize_event(event: Event, db: Session) -> dict:
    registration_url = f"{settings.frontend_url}/register/{event.qr_token}"
    total_seats = db.query(Seat).filter(Seat.event_id == event.id).count()
    available_seats = db.query(Seat).filter(Seat.event_id == event.id, Seat.status == "AVAILABLE").count()
    allocated_seats = total_seats - available_seats
    confirmed_regs = db.query(Guest).filter(Guest.event_id == event.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"])).count()
    total_attendees = (
        db.query(func.coalesce(func.sum(Guest.attendee_count), 0))
        .filter(Guest.event_id == event.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .scalar()
        or 0
    )
    checked_in_attendees = (
        db.query(func.coalesce(func.sum(Attendance.attendee_count), 0))
        .filter(Attendance.event_id == event.id, Attendance.status == "CHECKED_IN")
        .scalar()
        or 0
    )
    total_invitations = db.query(Invitation).filter(Invitation.event_id == event.id).count()
    total_announcements = db.query(Announcement).filter(Announcement.event_id == event.id).count()

    return {
        "id": event.id,
        "event_code": event.event_code,
        "organizer_id": event.organizer_id,
        "event_name": event.event_name,
        "bride_name": event.bride_name,
        "groom_name": event.groom_name,
        "event_date": event.event_date,
        "event_time": event.event_time,
        "venue_name": event.venue_name,
        "venue_address": event.venue_address,
        "total_capacity": event.total_capacity,
        "num_tables": event.num_tables,
        "seats_per_table": event.seats_per_table,
        "description": event.description,
        "qr_token": event.qr_token,
        "registration_url": registration_url,
        "qr_image_url": f"{settings.backend_url}/api/events/{event.id}/qr",
        "schedule": event.schedule_json or [],
        "is_demo": event.is_demo,
        "weather": {
            "condition": event.last_weather_condition,
            "temp_c": event.last_weather_temp_c,
            "humidity": event.last_weather_humidity,
            "wind_kph": event.last_weather_wind_kph,
            "notes": event.last_weather_notes,
            "source": event.last_weather_source,
            "updated_at": event.last_weather_updated_at.isoformat() if event.last_weather_updated_at else None,
        },
        "stats": {
            "total_invitations": total_invitations,
            "confirmed_registrations": confirmed_regs,
            "total_attendees": int(total_attendees),
            "checked_in_attendees": int(checked_in_attendees),
            "total_seats": total_seats,
            "available_seats": available_seats,
            "allocated_seats": allocated_seats,
            "total_announcements": total_announcements,
            "online_guests": ws_manager.online_guest_count(event.id),
        },
        "created_at": event.created_at.isoformat() if event.created_at else None,
    }


@router.get("")
def list_events(organizer: Organizer = Depends(get_current_organizer), db: Session = Depends(get_db)):
    events = db.query(Event).filter(Event.organizer_id == organizer.id).order_by(Event.id.desc()).all()
    return {"events": [serialize_event(ev, db) for ev in events]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    computed_capacity = payload.num_tables * payload.seats_per_table
    event_code = _generate_event_code(db)
    qr_token = f"qr-{event_code.lower()}-{secrets.token_hex(12)}"
    default_schedule = [
        {"time": "09:30 AM", "title": "Guest Welcome & Check-in", "location": "Main Entrance", "description": "Warm welcome and seating guidance."},
        {"time": payload.event_time, "title": "Wedding Ceremony", "location": payload.venue_name, "description": "Main wedding rituals."},
        {"time": "01:00 PM", "title": "Wedding Banquet & Dining", "location": "Dining Hall", "description": "Celebration feast for all guests."},
    ]
    schedule = [item.model_dump() for item in payload.schedule] if payload.schedule else default_schedule

    event = Event(
        event_code=event_code,
        organizer_id=organizer.id,
        event_name=payload.event_name.strip(),
        bride_name=payload.bride_name.strip(),
        groom_name=payload.groom_name.strip(),
        event_date=payload.event_date.strip(),
        event_time=payload.event_time.strip(),
        venue_name=payload.venue_name.strip(),
        venue_address=payload.venue_address.strip(),
        total_capacity=computed_capacity,
        num_tables=payload.num_tables,
        seats_per_table=payload.seats_per_table,
        description=payload.description.strip(),
        qr_token=qr_token,
        schedule_json=schedule,
        is_demo=False,
    )
    db.add(event)
    db.flush()
    initialize_event_seating(db, event)

    log_audit(
        db,
        "ORGANIZER",
        "CREATE_EVENT",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        entity_type="event",
        entity_id=event.event_code,
        details={"capacity": computed_capacity, "tables": payload.num_tables},
    )
    db.commit()
    return {"event": serialize_event(event, db)}


@router.get("/{event_id}")
def get_event(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    return {"event": serialize_event(event, db)}


@router.put("/{event_id}")
def update_event(
    event_id: int,
    payload: EventUpdateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    if payload.event_name is not None:
        event.event_name = payload.event_name.strip()
    if payload.bride_name is not None:
        event.bride_name = payload.bride_name.strip()
    if payload.groom_name is not None:
        event.groom_name = payload.groom_name.strip()
    if payload.event_date is not None:
        event.event_date = payload.event_date.strip()
    if payload.event_time is not None:
        event.event_time = payload.event_time.strip()
    if payload.venue_name is not None:
        event.venue_name = payload.venue_name.strip()
    if payload.venue_address is not None:
        event.venue_address = payload.venue_address.strip()
    if payload.description is not None:
        event.description = payload.description.strip()
    if payload.schedule is not None:
        event.schedule_json = [item.model_dump() for item in payload.schedule]

    log_audit(db, "ORGANIZER", "UPDATE_EVENT", event_id=event.id, actor_id=organizer.organizer_code, entity_type="event", entity_id=event.event_code)
    db.commit()
    return {"event": serialize_event(event, db)}


@router.get("/{event_id}/qr")
def get_event_qr_png(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    registration_url = f"{settings.frontend_url}/register/{event.qr_token}"
    qr = qrcode.QRCode(version=1, box_size=10, border=3, error_correction=qrcode.constants.ERROR_CORRECT_H)
    qr.add_data(registration_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1E1B4B", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{event.event_code}-qr.png"'},
    )


@router.get("/public/by-qr/{qr_token}")
def get_public_event_by_qr(qr_token: str, db: Session = Depends(get_db)):
    """Public non-sensitive event info returned when a guest scans the event QR code."""
    event = db.query(Event).filter(Event.qr_token == qr_token).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid or expired event QR code")
    available_seats = db.query(Seat).filter(Seat.event_id == event.id, Seat.status == "AVAILABLE").count()
    return {
        "event": {
            "id": event.id,
            "event_code": event.event_code,
            "event_name": event.event_name,
            "bride_name": event.bride_name,
            "groom_name": event.groom_name,
            "event_date": event.event_date,
            "event_time": event.event_time,
            "venue_name": event.venue_name,
            "venue_address": event.venue_address,
            "total_capacity": event.total_capacity,
            "available_seats": available_seats,
            "description": event.description,
            "schedule": event.schedule_json or [],
            "qr_token": event.qr_token,
            "is_demo": event.is_demo,
        }
    }
