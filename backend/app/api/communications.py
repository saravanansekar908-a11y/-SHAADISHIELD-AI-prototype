from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    Organizer,
    Event,
    Guest,
    Announcement,
    Notification,
    Translation,
)
from app.schemas.api_schemas import (
    AnnouncementCreateRequest,
    AnnouncementPreviewRequest,
    TranslationRequest,
)
from app.middleware.auth import get_current_organizer, get_current_actor, assert_organizer_owns_event
from app.services.personalization import get_guest_seating_summary, render_personalized_message
from app.services.translation import translation_service, SUPPORTED_LANGUAGES
from app.services.notification import notification_service
from app.services.queue import queue_service
from app.services.audit import log_audit
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Communications"])


def _delivery_stats(db: Session, announcement_id: int) -> dict:
    notifs = db.query(Notification).filter(Notification.announcement_id == announcement_id).all()
    counts = {"CREATED": 0, "QUEUED": 0, "DELIVERED": 0, "READ": 0, "FAILED": 0}
    for n in notifs:
        counts[n.status] = counts.get(n.status, 0) + 1
    counts["total"] = len(notifs)
    return counts


def serialize_announcement(db: Session, ann: Announcement) -> dict:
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
    return {
        "id": ann.id,
        "event_id": ann.event_id,
        "title": ann.title,
        "message_template": ann.message_template,
        "message_type": ann.message_type,
        "source_language": ann.source_language,
        "is_personalized": ann.is_personalized,
        "weather_meta": ann.weather_meta,
        "voice_message": voice_info,
        "translations": {
            t.target_language: {
                "translated_text": t.translated_text,
                "provider": t.provider,
                "is_demo": t.is_demo,
            }
            for t in translations
        },
        "delivery_stats": _delivery_stats(db, ann.id),
        "created_at": ann.created_at.isoformat() if ann.created_at else None,
    }


async def broadcast_announcement_to_event(
    db: Session,
    event: Event,
    announcement: Announcement,
    organizer_code: str,
) -> dict:
    """Create per-guest notification records and push live via WebSocket to connected guests."""
    confirmed_guests = (
        db.query(Guest)
        .filter(Guest.event_id == event.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .all()
    )

    queue_service.enqueue("BROADCAST_ANNOUNCEMENT", {"event_id": event.id, "announcement_id": announcement.id})
    delivered_live = 0
    queued_offline = 0
    now = datetime.now(timezone.utc)

    for g in confirmed_guests:
        existing_notif = (
            db.query(Notification)
            .filter(Notification.announcement_id == announcement.id, Notification.guest_id == g.id)
            .first()
        )
        if existing_notif:
            continue

        seating = get_guest_seating_summary(db, g.id)
        rendered = (
            render_personalized_message(announcement.message_template, event, g, seating)
            if announcement.is_personalized
            else announcement.message_template
        )

        notif = Notification(
            event_id=event.id,
            announcement_id=announcement.id,
            guest_id=g.id,
            channel="WEBSOCKET",
            status="CREATED",
            rendered_message=rendered,
        )
        db.add(notif)
        db.flush()

        payload = {
            "type": "NEW_ANNOUNCEMENT",
            "announcement": {
                "id": announcement.id,
                "notification_id": notif.id,
                "title": announcement.title,
                "message": rendered,
                "message_type": announcement.message_type,
                "source_language": announcement.source_language,
                "is_personalized": announcement.is_personalized,
                "weather_meta": announcement.weather_meta,
                "voice_message_id": announcement.voice_message_id,
                "created_at": announcement.created_at.isoformat() if announcement.created_at else now.isoformat(),
                "status": "DELIVERED",
            },
        }
        sent_live = await ws_manager.send_to_guest(event.id, g.id, payload)
        if sent_live:
            notif.status = "DELIVERED"
            notif.delivered_at = now
            delivered_live += 1
        else:
            notif.status = "QUEUED"
            queued_offline += 1
            # Optional external SNS notification adapter (no-op in local demo mode)
            notification_service.publish_sms_or_topic(rendered, phone_number=g.mobile_number, subject=announcement.title)

    log_audit(
        db,
        "ORGANIZER",
        "BROADCAST_ANNOUNCEMENT",
        event_id=event.id,
        actor_id=organizer_code,
        entity_type="announcement",
        entity_id=str(announcement.id),
        details={
            "type": announcement.message_type,
            "delivered_live": delivered_live,
            "queued_offline": queued_offline,
        },
    )
    db.flush()
    return {"delivered_live": delivered_live, "queued_offline": queued_offline, "total_recipients": len(confirmed_guests)}


@router.get("/api/languages")
def get_supported_languages():
    return {"languages": [{"code": k, "name": v} for k, v in SUPPORTED_LANGUAGES.items()]}


@router.get("/api/events/{event_id}/announcements")
def list_announcements(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    anns = (
        db.query(Announcement)
        .filter(Announcement.event_id == event.id)
        .order_by(Announcement.created_at.desc())
        .all()
    )
    return {"announcements": [serialize_announcement(db, a) for a in anns]}


@router.post("/api/events/{event_id}/announcements/preview")
def preview_personalized(
    event_id: int,
    payload: AnnouncementPreviewRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    sample_guests = (
        db.query(Guest)
        .filter(Guest.event_id == event.id, Guest.status.in_(["CONFIRMED", "CHECKED_IN"]))
        .order_by(Guest.id.asc())
        .limit(5)
        .all()
    )
    previews = []
    for g in sample_guests:
        seating = get_guest_seating_summary(db, g.id)
        previews.append(
            {
                "guest_name": g.full_name,
                "table_number": seating["table_number"],
                "seat_numbers": seating["seat_numbers"],
                "rendered_message": render_personalized_message(payload.message_template, event, g, seating),
            }
        )
    return {"previews": previews}


@router.post("/api/events/{event_id}/announcements", status_code=status.HTTP_201_CREATED)
async def create_and_broadcast_announcement(
    event_id: int,
    payload: AnnouncementCreateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)

    # Duplicate broadcast prevention via optional idempotency key
    if payload.idempotency_key:
        dup = (
            db.query(Announcement)
            .filter(
                Announcement.event_id == event.id,
                Announcement.idempotency_key == payload.idempotency_key,
            )
            .first()
        )
        if dup:
            return {"announcement": serialize_announcement(db, dup), "duplicate_prevented": True}

    has_template_vars = any(
        tok in payload.message_template
        for tok in ("{guest_name}", "{table_number}", "{seat_numbers}", "{event_name}", "{event_date}", "{event_time}")
    )
    ann = Announcement(
        event_id=event.id,
        organizer_id=organizer.id,
        title=payload.title.strip(),
        message_template=payload.message_template.strip(),
        message_type=payload.message_type.upper(),
        source_language=payload.source_language or "en",
        is_personalized=bool(payload.is_personalized or has_template_vars),
        idempotency_key=payload.idempotency_key,
        weather_meta=payload.weather_meta,
    )
    db.add(ann)
    db.flush()

    summary = await broadcast_announcement_to_event(db, event, ann, organizer.organizer_code)
    db.commit()
    return {"announcement": serialize_announcement(db, ann), "broadcast": summary}


@router.post("/api/announcements/{announcement_id}/translate")
def translate_announcement(
    announcement_id: int,
    payload: TranslationRequest,
    actor: dict = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    ann = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not ann:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")

    if actor["role"] == "ORGANIZER":
        assert_organizer_owns_event(db, actor["organizer"], ann.event_id)
    else:
        if actor["guest"].event_id != ann.event_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    target_lang = payload.target_language.lower()
    if target_lang not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported language: {target_lang}")

    existing = (
        db.query(Translation)
        .filter(Translation.announcement_id == ann.id, Translation.target_language == target_lang)
        .first()
    )
    if existing and not payload.manual_translation:
        return {
            "translation": {
                "announcement_id": ann.id,
                "target_language": existing.target_language,
                "translated_text": existing.translated_text,
                "provider": existing.provider,
                "is_demo": existing.is_demo,
            }
        }

    # For voice announcements, prefer translating the transcript text
    source_text = ann.message_template
    if ann.voice_message_id and ann.voice_message and ann.voice_message.transcription:
        source_text = ann.voice_message.transcription.text

    tr_res = translation_service.translate(
        text=source_text,
        target_language=target_lang,
        source_language=ann.source_language,
        manual_translation=payload.manual_translation,
    )
    if existing:
        existing.translated_text = tr_res["translated_text"]
        existing.provider = tr_res["provider"]
        existing.is_demo = tr_res["is_demo"]
    else:
        existing = Translation(
            announcement_id=ann.id,
            target_language=target_lang,
            translated_text=tr_res["translated_text"],
            provider=tr_res["provider"],
            is_demo=tr_res["is_demo"],
        )
        db.add(existing)
    db.commit()
    return {
        "translation": {
            "announcement_id": ann.id,
            "target_language": existing.target_language,
            "translated_text": existing.translated_text,
            "provider": existing.provider,
            "is_demo": existing.is_demo,
        }
    }
