from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Organizer, Announcement
from app.schemas.api_schemas import WeatherManualUpdateRequest, WeatherBroadcastRequest
from app.middleware.auth import get_current_organizer, assert_organizer_owns_event
from app.services.weather import weather_service, generate_weather_suggestions
from app.services.audit import log_audit
from app.api.communications import broadcast_announcement_to_event, serialize_announcement

router = APIRouter(prefix="/api/events/{event_id}/weather", tags=["Weather Alerts"])


@router.get("")
async def get_event_weather(
    event_id: int,
    refresh_live: bool = False,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    live_data = None
    if refresh_live and weather_service.is_live_configured:
        live_data = await weather_service.fetch_live_weather(event.venue_address or event.venue_name)
        if live_data:
            event.last_weather_condition = live_data["condition"]
            event.last_weather_temp_c = live_data["temp_c"]
            event.last_weather_humidity = live_data["humidity"]
            event.last_weather_wind_kph = live_data["wind_kph"]
            event.last_weather_notes = live_data["notes"]
            event.last_weather_source = live_data["source"]
            event.last_weather_updated_at = live_data["updated_at"]
            db.commit()

    condition = event.last_weather_condition or ""
    suggestions = (
        generate_weather_suggestions(condition, event.last_weather_temp_c, event.last_weather_wind_kph)
        if condition
        else []
    )
    return {
        "live_api_configured": weather_service.is_live_configured,
        "weather": {
            "condition": event.last_weather_condition,
            "temp_c": event.last_weather_temp_c,
            "humidity": event.last_weather_humidity,
            "wind_kph": event.last_weather_wind_kph,
            "notes": event.last_weather_notes,
            "source": event.last_weather_source or "NOT_SET",
            "updated_at": event.last_weather_updated_at.isoformat() if event.last_weather_updated_at else None,
        },
        "suggestions": suggestions,
    }


@router.post("/manual")
def set_manual_weather(
    event_id: int,
    payload: WeatherManualUpdateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    now = datetime.now(timezone.utc)
    event.last_weather_condition = payload.condition.strip()
    event.last_weather_temp_c = payload.temp_c
    event.last_weather_humidity = payload.humidity
    event.last_weather_wind_kph = payload.wind_kph
    event.last_weather_notes = (payload.notes or "").strip() or "Manually entered by organizer"
    event.last_weather_source = "MANUAL_ENTRY"
    event.last_weather_updated_at = now
    log_audit(
        db,
        "ORGANIZER",
        "UPDATE_WEATHER_MANUAL",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        details={"condition": event.last_weather_condition, "temp_c": event.last_weather_temp_c},
    )
    db.commit()
    suggestions = generate_weather_suggestions(event.last_weather_condition, event.last_weather_temp_c, event.last_weather_wind_kph)
    return {
        "weather": {
            "condition": event.last_weather_condition,
            "temp_c": event.last_weather_temp_c,
            "humidity": event.last_weather_humidity,
            "wind_kph": event.last_weather_wind_kph,
            "notes": event.last_weather_notes,
            "source": event.last_weather_source,
            "updated_at": event.last_weather_updated_at.isoformat(),
        },
        "suggestions": suggestions,
    }


@router.post("/broadcast", status_code=status.HTTP_201_CREATED)
async def broadcast_weather_alert(
    event_id: int,
    payload: WeatherBroadcastRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    if not payload.approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organizer approval is required before broadcasting weather alerts.",
        )

    now = datetime.now(timezone.utc)
    event.last_weather_condition = payload.condition.strip()
    if payload.temp_c is not None:
        event.last_weather_temp_c = payload.temp_c
    if payload.humidity is not None:
        event.last_weather_humidity = payload.humidity
    if payload.wind_kph is not None:
        event.last_weather_wind_kph = payload.wind_kph
    event.last_weather_source = event.last_weather_source or "MANUAL_ENTRY"
    event.last_weather_updated_at = now

    ann = Announcement(
        event_id=event.id,
        organizer_id=organizer.id,
        title=payload.title.strip() or f"Weather Alert: {payload.condition}",
        message_template=payload.message.strip(),
        message_type="WEATHER",
        source_language="en",
        is_personalized=False,
        weather_meta={
            "condition": payload.condition,
            "temp_c": payload.temp_c,
            "humidity": payload.humidity,
            "wind_kph": payload.wind_kph,
            "source": event.last_weather_source,
            "approved_by": organizer.full_name,
            "updated_at": now.isoformat(),
        },
    )
    db.add(ann)
    db.flush()

    summary = await broadcast_announcement_to_event(db, event, ann, organizer.organizer_code)
    db.commit()
    return {"announcement": serialize_announcement(db, ann), "broadcast": summary}
