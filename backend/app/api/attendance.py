from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Organizer, Invitation, Guest, Attendance, SeatAssignment, Seat
from app.schemas.api_schemas import CheckInRequest
from app.middleware.auth import get_current_organizer, assert_organizer_owns_event
from app.services.audit import log_audit
from app.api.guests import serialize_guest

router = APIRouter(prefix="/api/events/{event_id}/attendance", tags=["Attendance"])


@router.get("")
def get_attendance_dashboard(
    event_id: int,
    search: str = "",
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    invited_count = db.query(Invitation).filter(Invitation.event_id == event.id).count()
    invited_pending = db.query(Invitation).filter(Invitation.event_id == event.id, Invitation.status == "INVITED").count()
    confirmed_guests = (
        db.query(Guest)
        .filter(Guest.event_id == event.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .order_by(Guest.full_name.asc())
        .all()
    )
    checked_in_guests = [g for g in confirmed_guests if g.status == "CHECKED_IN"]
    not_yet_arrived = [g for g in confirmed_guests if g.status == "CONFIRMED"]

    total_confirmed_attendees = sum(g.attendee_count for g in confirmed_guests)
    total_checked_in_attendees = sum(g.attendee_count for g in checked_in_guests)

    filtered = confirmed_guests
    if search:
        s = search.strip().lower()
        filtered = [g for g in confirmed_guests if s in g.full_name.lower() or s in g.mobile_number]

    return {
        "stats": {
            "invited_total": invited_count,
            "invited_not_registered": invited_pending,
            "confirmed_groups": len(confirmed_guests),
            "checked_in_groups": len(checked_in_guests),
            "not_yet_arrived_groups": len(not_yet_arrived),
            "confirmed_attendees": total_confirmed_attendees,
            "checked_in_attendees": total_checked_in_attendees,
            "not_yet_arrived_attendees": total_confirmed_attendees - total_checked_in_attendees,
        },
        "guests": [serialize_guest(db, g) for g in filtered],
    }


@router.post("/{guest_id}/check-in")
def check_in_guest(
    event_id: int,
    guest_id: int,
    payload: CheckInRequest = CheckInRequest(),
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event.id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    if guest.status == "CANCELLED":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot check in a cancelled guest")
    if guest.status == "CHECKED_IN":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Guest is already checked in")

    now = datetime.now(timezone.utc)
    guest.status = "CHECKED_IN"

    att = db.query(Attendance).filter(Attendance.guest_id == guest.id).first()
    if att:
        att.status = "CHECKED_IN"
        att.checked_in_at = now
        att.checked_in_by = organizer.full_name
        att.notes = payload.notes or ""
    else:
        att = Attendance(
            event_id=event.id,
            guest_id=guest.id,
            status="CHECKED_IN",
            attendee_count=guest.attendee_count,
            checked_in_at=now,
            checked_in_by=organizer.full_name,
            notes=payload.notes or "",
        )
        db.add(att)

    inv = db.query(Invitation).filter(Invitation.event_id == event.id, Invitation.mobile_number == guest.mobile_number).first()
    if inv:
        inv.status = "CHECKED_IN"

    # Update assigned seats from RESERVED -> OCCUPIED
    active_assigns = (
        db.query(SeatAssignment)
        .filter(SeatAssignment.guest_id == guest.id, SeatAssignment.is_active == True)  # noqa: E712
        .all()
    )
    for a in active_assigns:
        seat = db.query(Seat).filter(Seat.id == a.seat_id).first()
        if seat:
            seat.status = "OCCUPIED"

    log_audit(
        db,
        "ORGANIZER",
        "CHECK_IN_GUEST",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        entity_type="guest",
        entity_id=str(guest.id),
        details={"attendees": guest.attendee_count},
    )
    db.commit()
    return {"message": f"{guest.full_name} checked in successfully", "guest": serialize_guest(db, guest)}
