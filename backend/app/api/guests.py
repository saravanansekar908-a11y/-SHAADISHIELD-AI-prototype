import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import (
    Organizer,
    Event,
    Invitation,
    Guest,
    GuestMember,
    Attendance,
    Announcement,
    Notification,
    Translation,
)
from app.schemas.api_schemas import (
    GuestRegisterRequest,
    GuestUpdateRequest,
    InvitationCreateRequest,
)
from app.middleware.auth import (
    create_guest_token,
    get_current_organizer,
    get_current_guest,
    assert_organizer_owns_event,
)
from app.middleware.rate_limit import rate_limiter, client_ip
from app.algorithms.seat_allocation import (
    allocate_seats_for_guest,
    release_seats_for_guest,
    SeatAllocationError,
)
from app.services.personalization import get_guest_seating_summary, render_personalized_message
from app.services.audit import log_audit
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Guests"])
settings = get_settings()


def serialize_guest(db: Session, guest: Guest) -> dict:
    seating = get_guest_seating_summary(db, guest.id)
    members = (
        db.query(GuestMember)
        .filter(GuestMember.guest_id == guest.id)
        .order_by(GuestMember.member_order.asc())
        .all()
    )
    att = db.query(Attendance).filter(Attendance.guest_id == guest.id).first()
    return {
        "id": guest.id,
        "event_id": guest.event_id,
        "full_name": guest.full_name,
        "mobile_number": guest.mobile_number,
        "attendee_count": guest.attendee_count,
        "family_details": guest.family_details,
        "preferred_language": guest.preferred_language,
        "status": guest.status,
        "is_demo": guest.is_demo,
        "registered_at": guest.registered_at.isoformat() if guest.registered_at else None,
        "checked_in_at": att.checked_in_at.isoformat() if att and att.checked_in_at else None,
        "members": [
            {"id": m.id, "member_name": m.member_name, "member_order": m.member_order, "is_primary": m.is_primary}
            for m in members
        ],
        "seating": seating,
    }


@router.post("/api/public/register/{qr_token}", status_code=status.HTTP_201_CREATED)
async def register_guest_via_qr(
    qr_token: str,
    payload: GuestRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    rate_limiter.check(f"guest_reg:{client_ip(request)}", settings.rate_limit_register_per_min, 60)

    event = db.query(Event).filter(Event.qr_token == qr_token).first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid event QR code")

    # Duplicate protection
    existing = (
        db.query(Guest)
        .filter(Guest.event_id == event.id, Guest.mobile_number == payload.mobile_number)
        .first()
    )
    if existing and existing.status != "CANCELLED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A registration with this mobile number already exists for this event.",
        )

    guest_status = "CONFIRMED" if payload.confirmed else "INVITED"
    guest = Guest(
        event_id=event.id,
        full_name=payload.full_name.strip(),
        mobile_number=payload.mobile_number,
        attendee_count=payload.attendee_count,
        family_details=payload.family_details.strip(),
        preferred_language=payload.preferred_language or "en",
        status=guest_status,
        access_token_id=f"gst-{secrets.token_hex(16)}",
        is_demo=False,
    )
    db.add(guest)
    db.flush()

    members = []
    for idx in range(1, payload.attendee_count + 1):
        m_name = guest.full_name if idx == 1 else f"{guest.full_name.split()[0]} Family Member {idx - 1}"
        member = GuestMember(
            guest_id=guest.id,
            event_id=event.id,
            member_name=m_name,
            member_order=idx,
            is_primary=(idx == 1),
        )
        db.add(member)
        members.append(member)
    db.flush()

    # Only allocate seats for CONFIRMED guests
    if guest_status == "CONFIRMED":
        try:
            allocate_seats_for_guest(db, event, guest, members, assigned_by="AUTO")
        except SeatAllocationError as exc:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc

        db.add(
            Attendance(
                event_id=event.id,
                guest_id=guest.id,
                status="CONFIRMED",
                attendee_count=guest.attendee_count,
            )
        )

        # Update or create matching invitation record
        inv = (
            db.query(Invitation)
            .filter(Invitation.event_id == event.id, Invitation.mobile_number == payload.mobile_number)
            .first()
        )
        if inv:
            inv.status = "CONFIRMED"
        else:
            db.add(
                Invitation(
                    event_id=event.id,
                    invitee_name=guest.full_name,
                    mobile_number=guest.mobile_number,
                    expected_attendees=guest.attendee_count,
                    status="CONFIRMED",
                )
            )

        # Backfill existing event announcements as QUEUED/DELIVERED so newly registered guests can view them
        seating = get_guest_seating_summary(db, guest.id)
        existing_anns = db.query(Announcement).filter(Announcement.event_id == event.id).order_by(Announcement.id.asc()).all()
        for ann in existing_anns:
            rendered = (
                render_personalized_message(ann.message_template, event, guest, seating)
                if ann.is_personalized
                else ann.message_template
            )
            db.add(
                Notification(
                    event_id=event.id,
                    announcement_id=ann.id,
                    guest_id=guest.id,
                    channel="IN_APP",
                    status="DELIVERED",
                    rendered_message=rendered,
                    delivered_at=datetime.now(timezone.utc),
                )
            )

    guest_token = create_guest_token(guest, event)
    log_audit(
        db,
        "GUEST",
        "GUEST_REGISTERED",
        event_id=event.id,
        actor_id=str(guest.id),
        entity_type="guest",
        entity_id=str(guest.id),
        details={"attendee_count": guest.attendee_count, "status": guest.status},
    )
    db.commit()

    serialized = serialize_guest(db, guest)
    await ws_manager.broadcast_to_organizers(
        event.id,
        {"type": "GUEST_REGISTERED", "guest": serialized},
    )

    return {
        "access_token": guest_token,
        "token_type": "bearer",
        "guest": serialized,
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
            "schedule": event.schedule_json or [],
        },
    }


@router.get("/api/events/{event_id}/guests")
def list_event_guests(
    event_id: int,
    search: str = "",
    status_filter: str = "",
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    query = db.query(Guest).filter(Guest.event_id == event.id)
    if status_filter:
        query = query.filter(Guest.status == status_filter.upper())
    guests = query.order_by(Guest.id.desc()).all()
    if search:
        s = search.strip().lower()
        guests = [g for g in guests if s in g.full_name.lower() or s in g.mobile_number]
    return {"guests": [serialize_guest(db, g) for g in guests]}


@router.get("/api/events/{event_id}/invitations")
def list_invitations(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    invitations = db.query(Invitation).filter(Invitation.event_id == event.id).order_by(Invitation.id.desc()).all()
    return {
        "invitations": [
            {
                "id": i.id,
                "invitee_name": i.invitee_name,
                "mobile_number": i.mobile_number,
                "expected_attendees": i.expected_attendees,
                "status": i.status,
                "created_at": i.created_at.isoformat() if i.created_at else None,
            }
            for i in invitations
        ]
    }


@router.post("/api/events/{event_id}/invitations", status_code=status.HTTP_201_CREATED)
def create_invitation(
    event_id: int,
    payload: InvitationCreateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    mobile = "".join(ch for ch in payload.mobile_number if ch.isdigit())
    existing = db.query(Invitation).filter(Invitation.event_id == event.id, Invitation.mobile_number == mobile).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invitation already exists for this mobile number")
    inv = Invitation(
        event_id=event.id,
        invitee_name=payload.invitee_name.strip(),
        mobile_number=mobile,
        expected_attendees=payload.expected_attendees,
        status="INVITED",
    )
    db.add(inv)
    db.commit()
    return {"invitation": {"id": inv.id, "invitee_name": inv.invitee_name, "mobile_number": inv.mobile_number, "expected_attendees": inv.expected_attendees, "status": inv.status}}


@router.post("/api/events/{event_id}/guests/{guest_id}/cancel")
def cancel_guest(
    event_id: int,
    guest_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    guest = db.query(Guest).filter(Guest.id == guest_id, Guest.event_id == event.id).first()
    if not guest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guest not found")
    if guest.status == "CANCELLED":
        return {"message": "Guest already cancelled", "released_seats": 0}
    released = release_seats_for_guest(db, guest.id, reason="Approved cancellation by organizer")
    guest.status = "CANCELLED"
    log_audit(
        db,
        "ORGANIZER",
        "CANCEL_GUEST",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        entity_type="guest",
        entity_id=str(guest.id),
        details={"released_seats": released},
    )
    db.commit()
    return {"message": "Guest cancelled and seats released", "released_seats": released, "guest": serialize_guest(db, guest)}


# --- Guest Self-Service Endpoints ---
@router.get("/api/guest/me")
def get_guest_profile(guest: Guest = Depends(get_current_guest), db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == guest.event_id).first()
    unread_count = (
        db.query(Notification)
        .filter(Notification.guest_id == guest.id, Notification.status != "READ")
        .count()
    )
    return {
        "guest": serialize_guest(db, guest),
        "unread_count": unread_count,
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
            "description": event.description,
            "schedule": event.schedule_json or [],
            "is_demo": event.is_demo,
            "weather": {
                "condition": event.last_weather_condition,
                "temp_c": event.last_weather_temp_c,
                "updated_at": event.last_weather_updated_at.isoformat() if event.last_weather_updated_at else None,
            },
        },
    }


@router.put("/api/guest/me")
def update_guest_profile(
    payload: GuestUpdateRequest,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    if payload.preferred_language is not None:
        guest.preferred_language = payload.preferred_language
    if payload.family_details is not None:
        guest.family_details = payload.family_details.strip()
    db.commit()
    return {"guest": serialize_guest(db, guest)}


@router.get("/api/guest/announcements")
def get_guest_announcements(guest: Guest = Depends(get_current_guest), db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == guest.event_id).first()
    seating = get_guest_seating_summary(db, guest.id)

    anns = (
        db.query(Announcement)
        .filter(Announcement.event_id == guest.event_id)
        .order_by(Announcement.created_at.desc())
        .all()
    )
    items = []
    for ann in anns:
        notif = (
            db.query(Notification)
            .filter(Notification.announcement_id == ann.id, Notification.guest_id == guest.id)
            .first()
        )
        if not notif:
            rendered = (
                render_personalized_message(ann.message_template, event, guest, seating)
                if ann.is_personalized
                else ann.message_template
            )
            notif = Notification(
                event_id=guest.event_id,
                announcement_id=ann.id,
                guest_id=guest.id,
                channel="IN_APP",
                status="DELIVERED",
                rendered_message=rendered,
                delivered_at=datetime.now(timezone.utc),
            )
            db.add(notif)
            db.flush()
        elif notif.status in ("CREATED", "QUEUED"):
            notif.status = "DELIVERED"
            notif.delivered_at = datetime.now(timezone.utc)
            db.flush()

        translations = db.query(Translation).filter(Translation.announcement_id == ann.id).all()
        voice_info = None
        if ann.voice_message_id and ann.voice_message:
            vm = ann.voice_message
            tr = vm.transcription
            voice_info = {
                "id": vm.id,
                "title": vm.title,
                "audio_url": f"/api/voice/{vm.id}/audio",
                "duration_seconds": vm.duration_seconds,
                "source_language": vm.source_language,
                "storage_provider": vm.storage_provider,
                "transcription": {
                    "text": tr.text if tr else "",
                    "language": tr.language if tr else vm.source_language,
                    "provider": tr.provider if tr else "NONE",
                    "is_demo": tr.is_demo if tr else True,
                    "status": tr.status if tr else "NONE",
                }
                if tr
                else None,
            }

        items.append(
            {
                "id": ann.id,
                "notification_id": notif.id,
                "title": ann.title,
                "message": notif.rendered_message,
                "original_template": ann.message_template,
                "message_type": ann.message_type,
                "source_language": ann.source_language,
                "is_personalized": ann.is_personalized,
                "weather_meta": ann.weather_meta,
                "status": notif.status,
                "created_at": ann.created_at.isoformat() if ann.created_at else None,
                "read_at": notif.read_at.isoformat() if notif.read_at else None,
                "voice_message": voice_info,
                "translations": {
                    t.target_language: {
                        "translated_text": t.translated_text,
                        "provider": t.provider,
                        "is_demo": t.is_demo,
                    }
                    for t in translations
                },
            }
        )
    db.commit()
    return {"announcements": items}


@router.post("/api/guest/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    guest: Guest = Depends(get_current_guest),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.guest_id == guest.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    if notif.status != "READ":
        notif.status = "READ"
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "READ", "notification_id": notif.id}
