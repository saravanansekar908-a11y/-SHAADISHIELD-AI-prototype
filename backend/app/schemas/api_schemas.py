from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class RegisterOrganizerRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    phone: Optional[str] = None
    company_name: Optional[str] = None


class OrganizerProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = None
    company_name: Optional[str] = None


# --- Events ---
class ScheduleItem(BaseModel):
    time: str
    title: str
    location: str = "Main Hall"
    description: str = ""


class EventCreateRequest(BaseModel):
    event_name: str = Field(min_length=3, max_length=180)
    bride_name: str = Field(min_length=1, max_length=120)
    groom_name: str = Field(min_length=1, max_length=120)
    event_date: str = Field(min_length=4, max_length=30)
    event_time: str = Field(min_length=2, max_length=30)
    venue_name: str = Field(min_length=2, max_length=180)
    venue_address: str = Field(min_length=3, max_length=500)
    num_tables: int = Field(ge=1, le=500)
    seats_per_table: int = Field(ge=1, le=30)
    total_capacity: Optional[int] = Field(default=None, ge=1, le=15000)
    description: str = ""
    schedule: Optional[List[ScheduleItem]] = None


class EventUpdateRequest(BaseModel):
    event_name: Optional[str] = Field(default=None, min_length=3, max_length=180)
    bride_name: Optional[str] = None
    groom_name: Optional[str] = None
    event_date: Optional[str] = None
    event_time: Optional[str] = None
    venue_name: Optional[str] = None
    venue_address: Optional[str] = None
    description: Optional[str] = None
    schedule: Optional[List[ScheduleItem]] = None


# --- Guest Registration ---
class GuestRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=140)
    mobile_number: str = Field(min_length=7, max_length=20)
    attendee_count: int = Field(ge=1, le=20)
    family_details: str = ""
    preferred_language: str = "en"
    confirmed: bool = True

    @field_validator("mobile_number")
    @classmethod
    def clean_mobile(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 7:
            raise ValueError("Please enter a valid mobile number (at least 7 digits).")
        return digits


class GuestUpdateRequest(BaseModel):
    preferred_language: Optional[str] = None
    family_details: Optional[str] = None


class InvitationCreateRequest(BaseModel):
    invitee_name: str = Field(min_length=2, max_length=140)
    mobile_number: str = Field(min_length=7, max_length=20)
    expected_attendees: int = Field(default=1, ge=1, le=20)


# --- Seats ---
class SeatReassignRequest(BaseModel):
    assignment_id: int
    target_seat_id: int
    reason: str = "Manual reassignment by organizer"


# --- Communications ---
class AnnouncementCreateRequest(BaseModel):
    title: str = Field(default="Wedding Update", min_length=1, max_length=160)
    message_template: str = Field(min_length=1, max_length=2000)
    message_type: str = "TEXT"  # TEXT | WELCOME | WEATHER
    source_language: str = "en"
    is_personalized: bool = False
    idempotency_key: Optional[str] = None
    weather_meta: Optional[dict] = None


class AnnouncementPreviewRequest(BaseModel):
    message_template: str = Field(min_length=1, max_length=2000)


class TranslationRequest(BaseModel):
    target_language: str = Field(min_length=2, max_length=10)
    manual_translation: Optional[str] = None


# --- Voice ---
class TranscriptionUpdateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    language: str = "en"


# --- Weather ---
class WeatherManualUpdateRequest(BaseModel):
    condition: str = Field(min_length=2, max_length=120)
    temp_c: Optional[float] = Field(default=None, ge=-30, le=60)
    humidity: Optional[int] = Field(default=None, ge=0, le=100)
    wind_kph: Optional[float] = Field(default=None, ge=0, le=250)
    notes: Optional[str] = ""


class WeatherBroadcastRequest(BaseModel):
    title: str = "Weather Alert"
    message: str = Field(min_length=5, max_length=1500)
    condition: str
    temp_c: Optional[float] = None
    humidity: Optional[int] = None
    wind_kph: Optional[float] = None
    approved: bool = True


# --- Attendance ---
class CheckInRequest(BaseModel):
    notes: Optional[str] = ""
