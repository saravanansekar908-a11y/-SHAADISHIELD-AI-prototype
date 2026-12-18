from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import (
    Organizer,
    Guest,
    Announcement,
    VoiceMessage,
    Notification,
    AuditLog,
    Seat,
)
from app.middleware.auth import get_current_organizer, assert_organizer_owns_event
from app.services.storage import storage_service
from app.services.transcription import transcription_service
from app.services.translation import translation_service
from app.services.notification import notification_service
from app.services.queue import queue_service
from app.services.weather import weather_service

router = APIRouter(tags=["Reports & System"])
settings = get_settings()


@router.get("/api/events/{event_id}/reports")
def get_event_reports(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    guests = db.query(Guest).filter(Guest.event_id == event.id).all()
    anns = db.query(Announcement).filter(Announcement.event_id == event.id).all()
    voices = db.query(VoiceMessage).filter(VoiceMessage.event_id == event.id).all()
    notifs = db.query(Notification).filter(Notification.event_id == event.id).all()
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.event_id == event.id)
        .order_by(AuditLog.id.desc())
        .limit(40)
        .all()
    )

    by_status = {}
    by_lang = {}
    for g in guests:
        by_status[g.status] = by_status.get(g.status, 0) + 1
        by_lang[g.preferred_language] = by_lang.get(g.preferred_language, 0) + 1

    notif_status = {}
    for n in notifs:
        notif_status[n.status] = notif_status.get(n.status, 0) + 1

    ann_types = {}
    for a in anns:
        ann_types[a.message_type] = ann_types.get(a.message_type, 0) + 1

    total_seats = db.query(Seat).filter(Seat.event_id == event.id).count()
    available_seats = db.query(Seat).filter(Seat.event_id == event.id, Seat.status == "AVAILABLE").count()
    reserved_seats = db.query(Seat).filter(Seat.event_id == event.id, Seat.status == "RESERVED").count()
    occupied_seats = db.query(Seat).filter(Seat.event_id == event.id, Seat.status == "OCCUPIED").count()

    return {
        "event_code": event.event_code,
        "event_name": event.event_name,
        "guests_by_status": by_status,
        "guests_by_language": by_lang,
        "announcements_by_type": ann_types,
        "notification_delivery": notif_status,
        "total_voice_messages": len(voices),
        "seating": {
            "total": total_seats,
            "available": available_seats,
            "reserved": reserved_seats,
            "occupied": occupied_seats,
        },
        "audit_logs": [
            {
                "id": l.id,
                "actor_role": l.actor_role,
                "actor_id": l.actor_id,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details": l.details,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
    }


@router.get("/api/system/status")
def get_system_status():
    return {
        "app_name": settings.app_name,
        "app_mode": settings.app_mode,
        "database": "PostgreSQL" if settings.database_url.startswith("postgres") else "SQLite (Local Demo)",
        "adapters": {
            "storage": {"service": "Amazon S3", "active_provider": storage_service.provider_name, "configured": settings.s3_configured},
            "transcription": {"service": "Amazon Transcribe", "active_provider": transcription_service.provider_name, "configured": settings.aws_configured},
            "translation": {"service": "Amazon Translate", "active_provider": translation_service.provider_name, "configured": settings.aws_configured},
            "notifications": {"service": "Amazon SNS", "active_provider": notification_service.provider_name, "configured": settings.sns_configured},
            "queue": {"service": "Amazon SQS", "active_provider": queue_service.provider_name, "configured": settings.sqs_configured},
            "weather": {"service": "OpenWeatherMap API", "active_provider": "LIVE_API" if weather_service.is_live_configured else "MANUAL_ENTRY", "configured": weather_service.is_live_configured},
        },
    }
