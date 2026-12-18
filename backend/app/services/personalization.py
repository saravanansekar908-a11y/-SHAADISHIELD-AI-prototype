from sqlalchemy.orm import Session
from app.models.entities import Event, Guest, SeatAssignment, SeatingTable, Seat


def get_guest_seating_summary(db: Session, guest_id: int) -> dict:
    assignments = (
        db.query(SeatAssignment, SeatingTable, Seat)
        .join(SeatingTable, SeatAssignment.table_id == SeatingTable.id)
        .join(Seat, SeatAssignment.seat_id == Seat.id)
        .filter(
            SeatAssignment.guest_id == guest_id,
            SeatAssignment.is_active == True,  # noqa: E712
        )
        .order_by(SeatingTable.table_number.asc(), Seat.seat_number.asc())
        .all()
    )
    if not assignments:
        return {
            "table_number": "Unassigned",
            "table_labels": [],
            "seat_numbers": "Pending allocation",
            "seat_codes": [],
            "seats_detail": [],
        }

    table_labels = sorted({t.table_label for _, t, _ in assignments})
    seat_codes = [s.seat_code for _, _, s in assignments]
    seats_detail = [
        {
            "assignment_id": a.id,
            "seat_id": s.id,
            "seat_code": s.seat_code,
            "seat_number": s.seat_number,
            "table_id": t.id,
            "table_number": t.table_number,
            "table_label": t.table_label,
            "zone": t.zone,
            "occupant_name": a.occupant_name,
            "seat_status": s.status,
            "assigned_by": a.assigned_by,
            "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
        }
        for a, t, s in assignments
    ]
    return {
        "table_number": ", ".join(table_labels),
        "table_labels": table_labels,
        "seat_numbers": ", ".join(seat_codes),
        "seat_codes": seat_codes,
        "seats_detail": seats_detail,
    }


def render_personalized_message(template: str, event: Event, guest: Guest, seating: dict) -> str:
    context = {
        "guest_name": guest.full_name,
        "table_number": seating["table_number"],
        "seat_numbers": seating["seat_numbers"],
        "event_name": event.event_name,
        "event_date": event.event_date,
        "event_time": event.event_time,
    }
    result = template
    for key, value in context.items():
        result = result.replace("{" + key + "}", str(value))
    return result
