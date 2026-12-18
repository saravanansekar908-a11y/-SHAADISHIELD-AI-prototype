import io
import os
import sys
import wave
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Isolate tests on a dedicated SQLite DB
TEST_DB = Path(__file__).resolve().parent / "test_shaadishield.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["APP_MODE"] = "LOCAL_DEMO"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.database.session import Base, engine, SessionLocal  # noqa: E402
from app.database.seed import seed_demo_data, DEMO_ORGANIZER_EMAIL, DEMO_ORGANIZER_PASSWORD  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if TEST_DB.exists():
        TEST_DB.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    engine.dispose()
    if TEST_DB.exists():
        try:
            TEST_DB.unlink()
        except PermissionError:
            pass


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(struct.pack("<" + "h" * 800, *([0] * 800)))
    return buf.getvalue()


def test_01_organizer_auth(client):
    res = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD})
    assert res.status_code == 200
    data = res.json()
    assert data["access_token"]
    assert data["organizer"]["email"] == DEMO_ORGANIZER_EMAIL

    bad = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": "wrong"})
    assert bad.status_code == 401


def test_02_event_creation_and_03_qr_generation(client):
    token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    ev_res = client.post(
        "/api/events",
        headers=_auth_header(token),
        json={
            "event_name": "Test Royal Wedding",
            "bride_name": "Neha",
            "groom_name": "Rohan",
            "event_date": "2027-01-15",
            "event_time": "11:00 AM",
            "venue_name": "Palace Hall",
            "venue_address": "10 MG Road, Bengaluru",
            "num_tables": 2,
            "seats_per_table": 5,
            "description": "Integration test event",
        },
    )
    assert ev_res.status_code == 201
    event = ev_res.json()["event"]
    assert event["event_code"].startswith("EVT")
    assert event["total_capacity"] == 10

    qr_res = client.get(f"/api/events/{event['id']}/qr")
    assert qr_res.status_code == 200
    assert qr_res.headers["content-type"] == "image/png"
    assert len(qr_res.content) > 200

    pub_res = client.get(f"/api/events/public/by-qr/{event['qr_token']}")
    assert pub_res.status_code == 200
    assert pub_res.json()["event"]["event_code"] == event["event_code"]


def test_04_guest_registration_05_seat_allocation_06_duplicate_prevention(client):
    token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    events = client.get("/api/events", headers=_auth_header(token)).json()["events"]
    ev = next(e for e in events if e["event_name"] == "Test Royal Wedding")

    reg = client.post(
        f"/api/public/register/{ev['qr_token']}",
        json={
            "full_name": "Arun Tester",
            "mobile_number": "9000011111",
            "attendee_count": 4,
            "family_details": "Test Family",
            "preferred_language": "ta",
            "confirmed": True,
        },
    )
    assert reg.status_code == 201
    payload = reg.json()
    assert len(payload["guest"]["seating"]["seats_detail"]) == 4
    # All 4 should be consecutive on Table 01
    assert payload["guest"]["seating"]["table_number"] == "Table 01"

    # Duplicate prevention
    dup = client.post(
        f"/api/public/register/{ev['qr_token']}",
        json={
            "full_name": "Arun Duplicate",
            "mobile_number": "9000011111",
            "attendee_count": 2,
            "confirmed": True,
        },
    )
    assert dup.status_code == 409


def test_07_broadcast_08_personalized_15_offline_messages(client):
    org_token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    events = client.get("/api/events", headers=_auth_header(org_token)).json()["events"]
    ev = next(e for e in events if e["event_name"] == "Test Royal Wedding")

    # Send personalized broadcast while guest is offline
    b_res = client.post(
        f"/api/events/{ev['id']}/announcements",
        headers=_auth_header(org_token),
        json={
            "title": "Welcome Personalized",
            "message_template": "Welcome, {guest_name}! Please proceed to {table_number}.",
            "message_type": "WELCOME",
            "is_personalized": True,
        },
    )
    assert b_res.status_code == 201
    assert b_res.json()["broadcast"]["queued_offline"] >= 1

    # Register second guest and verify offline retrieval works
    g2 = client.post(
        f"/api/public/register/{ev['qr_token']}",
        json={"full_name": "Suresh Guest", "mobile_number": "9000022222", "attendee_count": 2, "confirmed": True},
    )
    assert g2.status_code == 201
    g2_token = g2.json()["access_token"]
    anns = client.get("/api/guest/announcements", headers=_auth_header(g2_token)).json()["announcements"]
    welcome = next(a for a in anns if a["title"] == "Welcome Personalized")
    assert "Welcome, Suresh Guest!" in welcome["message"]
    assert "Table" in welcome["message"]


def test_09_voice_10_transcription_11_translation(client):
    org_token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    events = client.get("/api/events", headers=_auth_header(org_token)).json()["events"]
    ev = next(e for e in events if e["event_name"] == "Test Royal Wedding")

    wav_bytes = _make_wav_bytes()
    v_res = client.post(
        f"/api/events/{ev['id']}/voice",
        headers=_auth_header(org_token),
        files={"audio": ("test.wav", wav_bytes, "audio/wav")},
        data={"title": "Dinner Voice Alert", "source_language": "en", "duration_seconds": "2", "broadcast": "true"},
    )
    assert v_res.status_code == 201
    vm = v_res.json()["voice_message"]
    assert vm["transcription"]["is_demo"] is True

    # Organizer edits transcript manually
    edit_res = client.put(
        f"/api/voice/{vm['id']}/transcription",
        headers=_auth_header(org_token),
        json={"text": "Dinner is now available.", "language": "en"},
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["voice_message"]["transcription"]["provider"] == "MANUAL"

    # Translate to Tamil
    ann_id = v_res.json()["announcement"]["id"]
    tr_res = client.post(
        f"/api/announcements/{ann_id}/translate",
        headers=_auth_header(org_token),
        json={"target_language": "ta"},
    )
    assert tr_res.status_code == 200
    assert tr_res.json()["translation"]["translated_text"]
    assert tr_res.json()["translation"]["is_demo"] is True

    # Authorized audio playback works
    audio_res = client.get(vm["audio_url"], headers=_auth_header(org_token))
    assert audio_res.status_code == 200
    assert audio_res.content[:4] == b"RIFF"


def test_12_weather_announcement(client):
    org_token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    events = client.get("/api/events", headers=_auth_header(org_token)).json()["events"]
    ev = next(e for e in events if e["event_name"] == "Test Royal Wedding")

    m_res = client.post(
        f"/api/events/{ev['id']}/weather/manual",
        headers=_auth_header(org_token),
        json={"condition": "Heavy Rain", "temp_c": 26, "humidity": 90, "wind_kph": 25},
    )
    assert m_res.status_code == 200
    suggestion = m_res.json()["suggestions"][0]
    assert "indoor" in suggestion.lower()

    # Unapproved broadcast rejected
    unapproved = client.post(
        f"/api/events/{ev['id']}/weather/broadcast",
        headers=_auth_header(org_token),
        json={"title": "Rain", "message": suggestion, "condition": "Heavy Rain", "approved": False},
    )
    assert unapproved.status_code == 400

    approved = client.post(
        f"/api/events/{ev['id']}/weather/broadcast",
        headers=_auth_header(org_token),
        json={"title": "Rain Alert", "message": suggestion, "condition": "Heavy Rain", "approved": True},
    )
    assert approved.status_code == 201


def test_13_attendance_checkin(client):
    org_token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    events = client.get("/api/events", headers=_auth_header(org_token)).json()["events"]
    ev = next(e for e in events if e["event_name"] == "Test Royal Wedding")

    guests = client.get(f"/api/events/{ev['id']}/guests", headers=_auth_header(org_token)).json()["guests"]
    target = next(g for g in guests if g["full_name"] == "Arun Tester")

    ci = client.post(f"/api/events/{ev['id']}/attendance/{target['id']}/check-in", headers=_auth_header(org_token), json={})
    assert ci.status_code == 200
    assert ci.json()["guest"]["status"] == "CHECKED_IN"

    # Duplicate check-in prevented
    dup_ci = client.post(f"/api/events/{ev['id']}/attendance/{target['id']}/check-in", headers=_auth_header(org_token), json={})
    assert dup_ci.status_code == 409


def test_14_authorization_isolation(client):
    # Register a second organizer and verify they cannot access organizer 1's event
    org2 = client.post(
        "/api/auth/register",
        json={"full_name": "Other Organizer", "email": "other@example.com", "password": "StrongPassword@123"},
    )
    assert org2.status_code == 201
    org2_token = org2.json()["access_token"]

    denied = client.get("/api/events/1/guests", headers=_auth_header(org2_token))
    assert denied.status_code == 403


def test_16_seat_concurrency(client):
    org_token = client.post("/api/auth/login", json={"email": DEMO_ORGANIZER_EMAIL, "password": DEMO_ORGANIZER_PASSWORD}).json()["access_token"]
    # Event with exactly 4 seats left (1 table x 4 seats)
    ev = client.post(
        "/api/events",
        headers=_auth_header(org_token),
        json={
            "event_name": "Concurrency Wedding",
            "bride_name": "A",
            "groom_name": "B",
            "event_date": "2027-02-10",
            "event_time": "10:00 AM",
            "venue_name": "Tiny Hall",
            "venue_address": "Chennai",
            "num_tables": 1,
            "seats_per_table": 4,
        },
    ).json()["event"]

    def attempt(idx: int):
        return client.post(
            f"/api/public/register/{ev['qr_token']}",
            json={"full_name": f"Racer {idx}", "mobile_number": f"911110000{idx}", "attendee_count": 3, "confirmed": True},
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, range(4)))

    statuses = [r.status_code for r in results]
    # Only ONE group of 3 can fit into 4 seats!
    assert statuses.count(201) == 1
    assert statuses.count(409) == 3

    layout = client.get(f"/api/events/{ev['id']}/seats/layout", headers=_auth_header(org_token)).json()
    assert layout["summary"]["allocated_seats"] == 3
    assert layout["summary"]["available_seats"] == 1
