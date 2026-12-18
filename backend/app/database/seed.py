import math
import secrets
import struct
import wave
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import SessionLocal, init_db
from app.models.entities import (
    Organizer,
    Event,
    Invitation,
    Guest,
    GuestMember,
    Announcement,
    VoiceMessage,
    Transcription,
    Translation,
    Notification,
    Attendance,
)
from app.middleware.auth import hash_password
from app.algorithms.seat_allocation import initialize_event_seating, allocate_seats_for_guest
from app.services.personalization import get_guest_seating_summary, render_personalized_message
from app.services.translation import translation_service

settings = get_settings()

DEMO_ORGANIZER_EMAIL = "organizer@shaadishield.com"
DEMO_ORGANIZER_PASSWORD = "Demo@12345"
DEMO_EVENT_CODE = "EVT1001"


def _create_demo_wav(file_key: str) -> float:
    """Create a short, clean, playable WAV chime/tone file for the demo voice announcement."""
    dest = settings.upload_path / file_key
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return 3.0
    sample_rate = 16000
    duration = 3.0
    num_samples = int(sample_rate * duration)
    with wave.open(str(dest), "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        frames = bytearray()
        for i in range(num_samples):
            t = i / sample_rate
            # Gentle 3-note wedding welcome chime (C5 -> E5 -> G5)
            if t < 1.0:
                freq = 523.25
                env = math.exp(-3.0 * t)
            elif t < 2.0:
                freq = 659.25
                env = math.exp(-3.0 * (t - 1.0))
            else:
                freq = 783.99
                env = math.exp(-2.5 * (t - 2.0))
            val = int(10000 * env * math.sin(2.0 * math.pi * freq * t))
            frames.extend(struct.pack("<h", val))
        wav_file.writeframes(bytes(frames))
    return duration


def seed_demo_data(db: Session) -> dict:
    """Idempotent seed for demo organizer, EVT1001, 15 guests, seats, announcements & sample voice."""
    organizer = db.query(Organizer).filter(Organizer.email == DEMO_ORGANIZER_EMAIL).first()
    if not organizer:
        organizer = Organizer(
            organizer_code="ORG1001",
            full_name="Meera Krishnan",
            email=DEMO_ORGANIZER_EMAIL,
            phone="+91 98400 11223",
            company_name="ShaadiShield Events (Demo)",
            password_hash=hash_password(DEMO_ORGANIZER_PASSWORD),
            is_active=True,
        )
        db.add(organizer)
        db.flush()

    event = db.query(Event).filter(Event.event_code == DEMO_EVENT_CODE).first()
    if not event:
        event = Event(
            event_code=DEMO_EVENT_CODE,
            organizer_id=organizer.id,
            event_name="Arun & Priya Wedding",
            bride_name="Priya Sharma",
            groom_name="Arun Kumar",
            event_date="2026-12-22",
            event_time="10:30 AM",
            venue_name="Grand Royal Convention Hall",
            venue_address="42 Anna Salai, Teynampet, Chennai, Tamil Nadu 600018",
            total_capacity=100,
            num_tables=10,
            seats_per_table=10,
            description=(
                "DEMO EVENT: Traditional wedding ceremony followed by a royal South & North Indian feast. "
                "Please use this portal for your seat assignment and live event announcements."
            ),
            qr_token="demo-qr-evt1001-arun-priya",
            schedule_json=[
                {"time": "09:00 AM", "title": "Guest Welcome & Refreshments", "location": "Main Foyer", "description": "Welcome drinks and check-in assistance."},
                {"time": "10:30 AM", "title": "Wedding Ceremony (Muhurtham)", "location": "Main Mandapam", "description": "Sacred wedding rituals and blessings."},
                {"time": "12:15 PM", "title": "Family Photography", "location": "Stage Front", "description": "Group photos with the bride and groom."},
                {"time": "01:00 PM", "title": "Royal Wedding Feast (Dining)", "location": "Banquet Hall A", "description": "Traditional multi-course wedding lunch."},
                {"time": "03:00 PM", "title": "Reception & Cultural Music", "location": "Indoor Lawn", "description": "Live classical and contemporary ensemble."},
            ],
            is_demo=True,
            last_weather_condition="Partly Cloudy",
            last_weather_temp_c=29.0,
            last_weather_humidity=68,
            last_weather_wind_kph=14.0,
            last_weather_notes="Demo weather reading entered manually.",
            last_weather_source="MANUAL_DEMO",
            last_weather_updated_at=datetime.now(timezone.utc) - timedelta(minutes=25),
        )
        db.add(event)
        db.flush()
        initialize_event_seating(db, event)

    sample_guests = [
        ("Arun Kumar", "9876543210", 4, "Groom's close family", "en", "CHECKED_IN"),
        ("Suresh Patel", "9876543211", 3, "Colleague group", "hi", "CHECKED_IN"),
        ("Priya Nair", "9876543212", 2, "Bride's friend", "en", "CHECKED_IN"),
        ("Karthik Subramanian", "9876543213", 4, "Uncle & family", "ta", "CONFIRMED"),
        ("Ananya Reddy", "9876543214", 2, "College friends", "te", "CHECKED_IN"),
        ("Vikram Singh", "9876543215", 3, "Family friends", "hi", "CONFIRMED"),
        ("Divya Krishnan", "9876543216", 2, "Cousin & spouse", "ta", "CONFIRMED"),
        ("Rajesh Iyer", "9876543217", 5, "Extended family", "ta", "CHECKED_IN"),
        ("Sneha Menon", "9876543218", 2, "Design team friends", "ml", "CONFIRMED"),
        ("Manoj Verma", "9876543219", 3, "Neighbors from Delhi", "hi", "CONFIRMED"),
        ("Lakshmi Narayanan", "9876543220", 4, "Grandparents & aunt", "ta", "CONFIRMED"),
        ("Deepak Joshi", "9876543221", 2, "Business partner", "en", "CONFIRMED"),
        ("Kavitha Rajan", "9876543222", 3, "School friends", "ta", "CHECKED_IN"),
        ("Rohan Deshmukh", "9876543223", 2, "Groom's roommate", "en", "CONFIRMED"),
        ("Meenakshi Sundaram", "9876543224", 3, "Family well-wishers", "ta", "CONFIRMED"),
    ]

    # Seed invitations (including 3 invited-only who haven't confirmed yet)
    invited_only = [
        ("Harish Balakrishnan", "9876543290", 2),
        ("Pooja Agarwal", "9876543291", 3),
        ("Siddharth Rao", "9876543292", 1),
    ]
    for name, mobile, count in [(g[0], g[1], g[2]) for g in sample_guests]:
        exists = db.query(Invitation).filter(Invitation.event_id == event.id, Invitation.mobile_number == mobile).first()
        if not exists:
            db.add(Invitation(event_id=event.id, invitee_name=name, mobile_number=mobile, expected_attendees=count, status="CONFIRMED"))
    for name, mobile, count in invited_only:
        exists = db.query(Invitation).filter(Invitation.event_id == event.id, Invitation.mobile_number == mobile).first()
        if not exists:
            db.add(Invitation(event_id=event.id, invitee_name=name, mobile_number=mobile, expected_attendees=count, status="INVITED"))
    db.flush()

    created_guests = []
    for full_name, mobile, count, family_details, lang, status in sample_guests:
        guest = db.query(Guest).filter(Guest.event_id == event.id, Guest.mobile_number == mobile).first()
        if not guest:
            guest = Guest(
                event_id=event.id,
                full_name=full_name,
                mobile_number=mobile,
                attendee_count=count,
                family_details=family_details,
                preferred_language=lang,
                status=status,
                access_token_id=f"demo-gst-{secrets.token_hex(12)}",
                is_demo=True,
            )
            db.add(guest)
            db.flush()

            members = []
            for idx in range(1, count + 1):
                m_name = full_name if idx == 1 else f"{full_name.split()[0]} Family Member {idx - 1}"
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

            allocate_seats_for_guest(db, event, guest, members, assigned_by="AUTO")

            attendance = Attendance(
                event_id=event.id,
                guest_id=guest.id,
                status="CHECKED_IN" if status == "CHECKED_IN" else "CONFIRMED",
                attendee_count=count,
                checked_in_at=datetime.now(timezone.utc) - timedelta(minutes=15) if status == "CHECKED_IN" else None,
                checked_in_by="Reception Desk (Demo)" if status == "CHECKED_IN" else None,
            )
            db.add(attendance)
            db.flush()
        created_guests.append(guest)

    # Seed sample voice announcement
    existing_voice = db.query(VoiceMessage).filter(VoiceMessage.event_id == event.id).first()
    if not existing_voice:
        voice_key = f"{DEMO_EVENT_CODE}/demo-welcome-chime.wav"
        duration = _create_demo_wav(voice_key)
        voice_msg = VoiceMessage(
            event_id=event.id,
            organizer_id=organizer.id,
            title="Welcome Chime & Audio Greeting (Demo)",
            file_key=voice_key,
            original_filename="demo-welcome-chime.wav",
            mime_type="audio/wav",
            storage_provider="LOCAL_DEMO",
            duration_seconds=duration,
            source_language="en",
        )
        db.add(voice_msg)
        db.flush()

        db.add(
            Transcription(
                voice_message_id=voice_msg.id,
                text="Welcome to the wedding of Arun and Priya! Please proceed to your assigned tables. The ceremony begins shortly. (Sample Demo Transcript)",
                language="en",
                provider="LOCAL_DEMO",
                is_demo=True,
                status="COMPLETED",
            )
        )
        db.flush()
    else:
        voice_msg = existing_voice

    # Seed sample announcements
    existing_ann_count = db.query(Announcement).filter(Announcement.event_id == event.id).count()
    if existing_ann_count == 0:
        now = datetime.now(timezone.utc)
        sample_announcements = [
            ("Welcome to Arun & Priya Wedding!", "Welcome, {guest_name}! Please proceed to {table_number} (Seats: {seat_numbers}). We are delighted to celebrate {event_name} with you.", "WELCOME", True, None, now - timedelta(minutes=90)),
            ("Seating Reminder", "Please proceed to your assigned tables.", "TEXT", False, None, now - timedelta(minutes=65)),
            ("Ceremony Starting Soon", "The ceremony begins in 10 minutes.", "TEXT", False, None, now - timedelta(minutes=45)),
            ("Dining Announcement", "Dinner is now available.", "TEXT", False, None, now - timedelta(minutes=25)),
            ("Indoor Hall Weather Advisory", "Please move to the indoor hall.", "WEATHER", False, None, now - timedelta(minutes=12)),
            ("Welcome Voice Greeting (Demo)", "Welcome to the wedding of Arun and Priya! Please proceed to your assigned tables. The ceremony begins shortly. (Sample Demo Transcript)", "VOICE", False, voice_msg.id, now - timedelta(minutes=5)),
        ]
        all_guests = db.query(Guest).filter(Guest.event_id == event.id).all()
        for title, template, m_type, is_pers, vm_id, created_at in sample_announcements:
            ann = Announcement(
                event_id=event.id,
                organizer_id=organizer.id,
                title=title,
                message_template=template,
                message_type=m_type,
                source_language="en",
                voice_message_id=vm_id,
                is_personalized=is_pers,
                weather_meta={"condition": "Partly Cloudy", "source": "MANUAL_DEMO"} if m_type == "WEATHER" else None,
                created_at=created_at,
            )
            db.add(ann)
            db.flush()

            # Pre-generate Tamil & Hindi demo translations for standard messages
            if m_type in ("TEXT", "WEATHER"):
                for target_lang in ("ta", "hi"):
                    tr = translation_service.translate(template, target_lang, "en")
                    db.add(
                        Translation(
                            announcement_id=ann.id,
                            target_language=target_lang,
                            translated_text=tr["translated_text"],
                            provider=tr["provider"],
                            is_demo=tr["is_demo"],
                        )
                    )

            for g in all_guests:
                seating = get_guest_seating_summary(db, g.id)
                rendered = render_personalized_message(template, event, g, seating) if is_pers else template
                is_read = m_type in ("WELCOME", "TEXT") and created_at < now - timedelta(minutes=50)
                db.add(
                    Notification(
                        event_id=event.id,
                        announcement_id=ann.id,
                        guest_id=g.id,
                        channel="IN_APP",
                        status="READ" if is_read else "DELIVERED",
                        rendered_message=rendered,
                        delivered_at=created_at,
                        read_at=created_at + timedelta(minutes=2) if is_read else None,
                    )
                )
        db.flush()

    db.commit()
    return {
        "organizer_email": DEMO_ORGANIZER_EMAIL,
        "event_code": DEMO_EVENT_CODE,
        "event_id": event.id,
        "qr_token": event.qr_token,
    }


def run_seed():
    init_db()
    db = SessionLocal()
    try:
        result = seed_demo_data(db)
        print("Seed completed:", result)
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
