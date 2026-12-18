from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    UniqueConstraint,
    Index,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Organizer(Base):
    __tablename__ = "organizers"

    id = Column(Integer, primary_key=True, index=True)
    organizer_code = Column(String(32), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, nullable=False, index=True)
    phone = Column(String(30), nullable=True)
    company_name = Column(String(150), nullable=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    events = relationship("Event", back_populates="organizer", cascade="all, delete-orphan")


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    event_code = Column(String(32), unique=True, nullable=False, index=True)
    organizer_id = Column(Integer, ForeignKey("organizers.id", ondelete="CASCADE"), nullable=False, index=True)
    event_name = Column(String(180), nullable=False)
    bride_name = Column(String(120), nullable=False)
    groom_name = Column(String(120), nullable=False)
    event_date = Column(String(30), nullable=False)
    event_time = Column(String(30), nullable=False)
    venue_name = Column(String(180), nullable=False)
    venue_address = Column(Text, nullable=False)
    total_capacity = Column(Integer, nullable=False)
    num_tables = Column(Integer, nullable=False)
    seats_per_table = Column(Integer, nullable=False)
    description = Column(Text, default="", nullable=False)
    qr_token = Column(String(64), unique=True, nullable=False, index=True)
    schedule_json = Column(JSON, default=list, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    last_weather_condition = Column(String(120), nullable=True)
    last_weather_temp_c = Column(Float, nullable=True)
    last_weather_humidity = Column(Integer, nullable=True)
    last_weather_wind_kph = Column(Float, nullable=True)
    last_weather_notes = Column(Text, nullable=True)
    last_weather_source = Column(String(40), nullable=True)
    last_weather_updated_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    organizer = relationship("Organizer", back_populates="events")
    tables = relationship("SeatingTable", back_populates="event", cascade="all, delete-orphan")
    guests = relationship("Guest", back_populates="event", cascade="all, delete-orphan")
    invitations = relationship("Invitation", back_populates="event", cascade="all, delete-orphan")
    announcements = relationship("Announcement", back_populates="event", cascade="all, delete-orphan")
    voice_messages = relationship("VoiceMessage", back_populates="event", cascade="all, delete-orphan")


class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    invitee_name = Column(String(140), nullable=False)
    mobile_number = Column(String(30), nullable=False)
    expected_attendees = Column(Integer, default=1, nullable=False)
    status = Column(String(30), default="INVITED", nullable=False)  # INVITED | CONFIRMED | CHECKED_IN
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    event = relationship("Event", back_populates="invitations")

    __table_args__ = (
        UniqueConstraint("event_id", "mobile_number", name="uq_invitation_event_mobile"),
    )


class Guest(Base):
    __tablename__ = "guests"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name = Column(String(140), nullable=False)
    mobile_number = Column(String(30), nullable=False, index=True)
    attendee_count = Column(Integer, nullable=False, default=1)
    family_details = Column(Text, default="", nullable=False)
    preferred_language = Column(String(20), default="en", nullable=False)
    status = Column(String(30), default="CONFIRMED", nullable=False)  # INVITED | CONFIRMED | CHECKED_IN | CANCELLED
    access_token_id = Column(String(64), unique=True, nullable=False, index=True)
    is_demo = Column(Boolean, default=False, nullable=False)
    registered_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    event = relationship("Event", back_populates="guests")
    members = relationship("GuestMember", back_populates="guest", cascade="all, delete-orphan")
    seat_assignments = relationship("SeatAssignment", back_populates="guest", cascade="all, delete-orphan")
    attendance_record = relationship("Attendance", back_populates="guest", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("event_id", "mobile_number", name="uq_guest_event_mobile"),
        Index("ix_guest_event_status", "event_id", "status"),
    )


class GuestMember(Base):
    __tablename__ = "guest_members"

    id = Column(Integer, primary_key=True, index=True)
    guest_id = Column(Integer, ForeignKey("guests.id", ondelete="CASCADE"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    member_name = Column(String(140), nullable=False)
    member_order = Column(Integer, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    guest = relationship("Guest", back_populates="members")


class SeatingTable(Base):
    __tablename__ = "tables"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    table_number = Column(Integer, nullable=False)
    table_label = Column(String(40), nullable=False)
    capacity = Column(Integer, nullable=False)
    zone = Column(String(60), default="Main Hall", nullable=False)

    event = relationship("Event", back_populates="tables")
    seats = relationship("Seat", back_populates="table", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("event_id", "table_number", name="uq_table_event_number"),
    )


class Seat(Base):
    __tablename__ = "seats"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    table_id = Column(Integer, ForeignKey("tables.id", ondelete="CASCADE"), nullable=False, index=True)
    seat_number = Column(Integer, nullable=False)
    seat_code = Column(String(32), nullable=False)
    status = Column(String(20), default="AVAILABLE", nullable=False)  # AVAILABLE | RESERVED | OCCUPIED

    table = relationship("SeatingTable", back_populates="seats")
    assignments = relationship("SeatAssignment", back_populates="seat")

    __table_args__ = (
        UniqueConstraint("table_id", "seat_number", name="uq_seat_table_number"),
        Index("ix_seat_event_status", "event_id", "status"),
    )


class SeatAssignment(Base):
    __tablename__ = "seat_assignments"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    guest_id = Column(Integer, ForeignKey("guests.id", ondelete="CASCADE"), nullable=False, index=True)
    guest_member_id = Column(Integer, ForeignKey("guest_members.id", ondelete="SET NULL"), nullable=True)
    table_id = Column(Integer, ForeignKey("tables.id", ondelete="CASCADE"), nullable=False)
    seat_id = Column(Integer, ForeignKey("seats.id", ondelete="CASCADE"), nullable=False, index=True)
    occupant_name = Column(String(140), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    assigned_by = Column(String(40), default="AUTO", nullable=False)  # AUTO | MANUAL
    notes = Column(String(255), nullable=True)
    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    released_at = Column(DateTime(timezone=True), nullable=True)

    guest = relationship("Guest", back_populates="seat_assignments")
    seat = relationship("Seat", back_populates="assignments")
    table = relationship("SeatingTable")


class VoiceMessage(Base):
    __tablename__ = "voice_messages"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    organizer_id = Column(Integer, ForeignKey("organizers.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(160), default="Voice Announcement", nullable=False)
    file_key = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    mime_type = Column(String(80), default="audio/webm", nullable=False)
    storage_provider = Column(String(40), default="LOCAL_DEMO", nullable=False)
    duration_seconds = Column(Float, default=0.0, nullable=False)
    source_language = Column(String(20), default="en", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    event = relationship("Event", back_populates="voice_messages")
    transcription = relationship("Transcription", back_populates="voice_message", uselist=False, cascade="all, delete-orphan")


class Transcription(Base):
    __tablename__ = "transcriptions"

    id = Column(Integer, primary_key=True, index=True)
    voice_message_id = Column(Integer, ForeignKey("voice_messages.id", ondelete="CASCADE"), unique=True, nullable=False)
    text = Column(Text, default="", nullable=False)
    language = Column(String(20), default="en", nullable=False)
    provider = Column(String(40), default="LOCAL_DEMO", nullable=False)  # LOCAL_DEMO | AWS_TRANSCRIBE | MANUAL
    is_demo = Column(Boolean, default=True, nullable=False)
    status = Column(String(30), default="COMPLETED", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    voice_message = relationship("VoiceMessage", back_populates="transcription")


class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    organizer_id = Column(Integer, ForeignKey("organizers.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(160), default="Event Announcement", nullable=False)
    message_template = Column(Text, nullable=False)
    message_type = Column(String(30), default="TEXT", nullable=False)  # TEXT | WELCOME | VOICE | WEATHER
    source_language = Column(String(20), default="en", nullable=False)
    voice_message_id = Column(Integer, ForeignKey("voice_messages.id", ondelete="SET NULL"), nullable=True)
    weather_meta = Column(JSON, nullable=True)
    is_personalized = Column(Boolean, default=False, nullable=False)
    idempotency_key = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    event = relationship("Event", back_populates="announcements")
    voice_message = relationship("VoiceMessage")
    translations = relationship("Translation", back_populates="announcement", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="announcement", cascade="all, delete-orphan")


class Translation(Base):
    __tablename__ = "translations"

    id = Column(Integer, primary_key=True, index=True)
    announcement_id = Column(Integer, ForeignKey("announcements.id", ondelete="CASCADE"), nullable=False, index=True)
    target_language = Column(String(20), nullable=False)
    translated_text = Column(Text, nullable=False)
    provider = Column(String(40), default="LOCAL_DEMO", nullable=False)  # LOCAL_DEMO | AWS_TRANSLATE | MANUAL
    is_demo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    announcement = relationship("Announcement", back_populates="translations")

    __table_args__ = (
        UniqueConstraint("announcement_id", "target_language", name="uq_translation_announcement_lang"),
    )


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    announcement_id = Column(Integer, ForeignKey("announcements.id", ondelete="CASCADE"), nullable=False, index=True)
    guest_id = Column(Integer, ForeignKey("guests.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(30), default="WEBSOCKET", nullable=False)  # WEBSOCKET | SNS | IN_APP
    status = Column(String(20), default="CREATED", nullable=False)  # CREATED | QUEUED | DELIVERED | READ | FAILED
    rendered_message = Column(Text, nullable=False)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    announcement = relationship("Announcement", back_populates="notifications")
    guest = relationship("Guest")

    __table_args__ = (
        UniqueConstraint("announcement_id", "guest_id", name="uq_notification_ann_guest"),
        Index("ix_notification_guest_status", "guest_id", "status"),
    )


class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    guest_id = Column(Integer, ForeignKey("guests.id", ondelete="CASCADE"), unique=True, nullable=False)
    status = Column(String(20), default="CONFIRMED", nullable=False)  # CONFIRMED | CHECKED_IN
    attendee_count = Column(Integer, nullable=False, default=1)
    checked_in_at = Column(DateTime(timezone=True), nullable=True)
    checked_in_by = Column(String(120), nullable=True)
    notes = Column(String(255), nullable=True)

    guest = relationship("Guest", back_populates="attendance_record")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_role = Column(String(30), nullable=False)  # ORGANIZER | GUEST | SYSTEM
    actor_id = Column(String(64), nullable=True)
    action = Column(String(80), nullable=False, index=True)
    entity_type = Column(String(60), nullable=True)
    entity_id = Column(String(64), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
