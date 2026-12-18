from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import (
    Organizer,
    VoiceMessage,
    Transcription,
    Announcement,
)
from app.schemas.api_schemas import TranscriptionUpdateRequest
from app.middleware.auth import get_current_organizer, get_current_actor, assert_organizer_owns_event
from app.services.storage import storage_service
from app.services.transcription import transcription_service
from app.services.audit import log_audit
from app.api.communications import broadcast_announcement_to_event, serialize_announcement

router = APIRouter(tags=["Voice Announcements"])
settings = get_settings()

ALLOWED_MIME_PREFIXES = ("audio/", "video/webm", "application/octet-stream")


def _serialize_voice(vm: VoiceMessage) -> dict:
    tr = vm.transcription
    return {
        "id": vm.id,
        "event_id": vm.event_id,
        "title": vm.title,
        "audio_url": f"/api/voice/{vm.id}/audio",
        "original_filename": vm.original_filename,
        "mime_type": vm.mime_type,
        "storage_provider": vm.storage_provider,
        "duration_seconds": vm.duration_seconds,
        "source_language": vm.source_language,
        "created_at": vm.created_at.isoformat() if vm.created_at else None,
        "transcription": {
            "id": tr.id,
            "text": tr.text,
            "language": tr.language,
            "provider": tr.provider,
            "is_demo": tr.is_demo,
            "status": tr.status,
            "updated_at": tr.updated_at.isoformat() if tr.updated_at else None,
        }
        if tr
        else None,
    }


@router.get("/api/events/{event_id}/voice")
def list_voice_messages(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    vms = (
        db.query(VoiceMessage)
        .filter(VoiceMessage.event_id == event.id)
        .order_by(VoiceMessage.created_at.desc())
        .all()
    )
    return {"voice_messages": [_serialize_voice(vm) for vm in vms]}


@router.post("/api/events/{event_id}/voice", status_code=status.HTTP_201_CREATED)
async def upload_and_broadcast_voice(
    event_id: int,
    audio: UploadFile = File(...),
    title: str = Form("Voice Announcement"),
    source_language: str = Form("en"),
    duration_seconds: float = Form(0.0),
    manual_transcript: Optional[str] = Form(None),
    broadcast: bool = Form(True),
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    mime = audio.content_type or "audio/webm"
    if not any(mime.startswith(p) for p in ALLOWED_MIME_PREFIXES):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported audio format: {mime}")

    content = await audio.read()
    max_bytes = settings.max_audio_size_mb * 1024 * 1024
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio file is empty")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio exceeds {settings.max_audio_size_mb} MB limit",
        )

    file_key, provider = storage_service.save_audio(
        event_code=event.event_code,
        original_filename=audio.filename or "recording.webm",
        content=content,
        mime_type=mime,
    )

    vm = VoiceMessage(
        event_id=event.id,
        organizer_id=organizer.id,
        title=title.strip() or "Voice Announcement",
        file_key=file_key,
        original_filename=audio.filename or "recording.webm",
        mime_type=mime,
        storage_provider=provider,
        duration_seconds=max(0.0, float(duration_seconds or 0.0)),
        source_language=source_language or "en",
    )
    db.add(vm)
    db.flush()

    tr_res = transcription_service.transcribe(
        file_key=file_key,
        language=vm.source_language,
        manual_transcript=manual_transcript,
    )
    tr = Transcription(
        voice_message_id=vm.id,
        text=tr_res["text"],
        language=tr_res["language"],
        provider=tr_res["provider"],
        is_demo=tr_res["is_demo"],
        status=tr_res["status"],
    )
    db.add(tr)
    db.flush()

    announcement_data = None
    broadcast_summary = None
    if broadcast:
        ann = Announcement(
            event_id=event.id,
            organizer_id=organizer.id,
            title=vm.title,
            message_template=tr.text,
            message_type="VOICE",
            source_language=vm.source_language,
            voice_message_id=vm.id,
            is_personalized=False,
        )
        db.add(ann)
        db.flush()
        broadcast_summary = await broadcast_announcement_to_event(db, event, ann, organizer.organizer_code)
        announcement_data = serialize_announcement(db, ann)

    log_audit(
        db,
        "ORGANIZER",
        "UPLOAD_VOICE_MESSAGE",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        entity_type="voice_message",
        entity_id=str(vm.id),
        details={"storage": provider, "broadcast": broadcast, "transcript_provider": tr.provider},
    )
    db.commit()
    return {
        "voice_message": _serialize_voice(vm),
        "announcement": announcement_data,
        "broadcast": broadcast_summary,
    }


@router.put("/api/voice/{voice_id}/transcription")
def update_transcription(
    voice_id: int,
    payload: TranscriptionUpdateRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    vm = db.query(VoiceMessage).filter(VoiceMessage.id == voice_id).first()
    if not vm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice message not found")
    assert_organizer_owns_event(db, organizer, vm.event_id)

    tr = db.query(Transcription).filter(Transcription.voice_message_id == vm.id).first()
    if tr:
        tr.text = payload.text.strip()
        tr.language = payload.language
        tr.provider = "MANUAL"
        tr.is_demo = False
        tr.status = "COMPLETED"
    else:
        tr = Transcription(
            voice_message_id=vm.id,
            text=payload.text.strip(),
            language=payload.language,
            provider="MANUAL",
            is_demo=False,
            status="COMPLETED",
        )
        db.add(tr)

    # Keep linked announcement body in sync with edited transcript
    linked_ann = db.query(Announcement).filter(Announcement.voice_message_id == vm.id).first()
    if linked_ann:
        linked_ann.message_template = tr.text

    db.commit()
    return {"voice_message": _serialize_voice(vm)}


@router.get("/api/voice/{voice_id}/audio")
def stream_voice_audio(
    voice_id: int,
    actor: dict = Depends(get_current_actor),
    db: Session = Depends(get_db),
):
    vm = db.query(VoiceMessage).filter(VoiceMessage.id == voice_id).first()
    if not vm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Voice message not found")

    if actor["role"] == "ORGANIZER":
        assert_organizer_owns_event(db, actor["organizer"], vm.event_id)
    else:
        if actor["guest"].event_id != vm.event_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if not storage_service.exists(vm.file_key):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audio file missing from storage")

    data = storage_service.read_audio_bytes(vm.file_key)
    return Response(
        content=data,
        media_type=vm.mime_type or "audio/webm",
        headers={"Accept-Ranges": "bytes", "Cache-Control": "private, max-age=3600"},
    )
