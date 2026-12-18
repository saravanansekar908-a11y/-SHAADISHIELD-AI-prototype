from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Organizer, SeatingTable, Seat, SeatAssignment, Guest
from app.schemas.api_schemas import SeatReassignRequest
from app.middleware.auth import get_current_organizer, assert_organizer_owns_event
from app.algorithms.seat_allocation import reassign_seat, SeatAllocationError
from app.services.audit import log_audit

router = APIRouter(prefix="/api/events/{event_id}/seats", tags=["Seats"])


@router.get("/layout")
def get_seating_layout(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    tables = (
        db.query(SeatingTable)
        .filter(SeatingTable.event_id == event.id)
        .order_by(SeatingTable.table_number.asc())
        .all()
    )

    total_seats = 0
    available_seats = 0
    reserved_seats = 0
    occupied_seats = 0

    tables_data = []
    for t in tables:
        seats = db.query(Seat).filter(Seat.table_id == t.id).order_by(Seat.seat_number.asc()).all()
        seat_items = []
        t_avail = t_res = t_occ = 0
        for s in seats:
            total_seats += 1
            if s.status == "AVAILABLE":
                available_seats += 1
                t_avail += 1
            elif s.status == "RESERVED":
                reserved_seats += 1
                t_res += 1
            else:
                occupied_seats += 1
                t_occ += 1

            active_assign = (
                db.query(SeatAssignment)
                .filter(SeatAssignment.seat_id == s.id, SeatAssignment.is_active == True)  # noqa: E712
                .first()
            )
            guest_name = None
            if active_assign:
                guest = db.query(Guest).filter(Guest.id == active_assign.guest_id).first()
                guest_name = guest.full_name if guest else active_assign.occupant_name

            seat_items.append(
                {
                    "id": s.id,
                    "seat_number": s.seat_number,
                    "seat_code": s.seat_code,
                    "status": s.status,
                    "assignment_id": active_assign.id if active_assign else None,
                    "guest_id": active_assign.guest_id if active_assign else None,
                    "guest_name": guest_name,
                    "occupant_name": active_assign.occupant_name if active_assign else None,
                    "assigned_by": active_assign.assigned_by if active_assign else None,
                }
            )
        allocated = t_res + t_occ
        tables_data.append(
            {
                "id": t.id,
                "table_number": t.table_number,
                "table_label": t.table_label,
                "zone": t.zone,
                "capacity": t.capacity,
                "available": t_avail,
                "reserved": t_res,
                "occupied": t_occ,
                "occupancy_pct": round((allocated / t.capacity) * 100, 1) if t.capacity else 0.0,
                "seats": seat_items,
            }
        )

    return {
        "summary": {
            "total_seats": total_seats,
            "available_seats": available_seats,
            "reserved_seats": reserved_seats,
            "occupied_seats": occupied_seats,
            "allocated_seats": reserved_seats + occupied_seats,
            "occupancy_pct": round(((reserved_seats + occupied_seats) / total_seats) * 100, 1) if total_seats else 0.0,
        },
        "tables": tables_data,
    }


@router.get("/history")
def get_allocation_history(
    event_id: int,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    rows = (
        db.query(SeatAssignment, Seat, SeatingTable, Guest)
        .join(Seat, SeatAssignment.seat_id == Seat.id)
        .join(SeatingTable, SeatAssignment.table_id == SeatingTable.id)
        .join(Guest, SeatAssignment.guest_id == Guest.id)
        .filter(SeatAssignment.event_id == event.id)
        .order_by(SeatAssignment.id.desc())
        .limit(100)
        .all()
    )
    return {
        "history": [
            {
                "id": a.id,
                "guest_name": g.full_name,
                "occupant_name": a.occupant_name,
                "table_label": t.table_label,
                "seat_code": s.seat_code,
                "is_active": a.is_active,
                "assigned_by": a.assigned_by,
                "notes": a.notes,
                "assigned_at": a.assigned_at.isoformat() if a.assigned_at else None,
                "released_at": a.released_at.isoformat() if a.released_at else None,
            }
            for a, s, t, g in rows
        ]
    }


@router.post("/reassign")
def manual_reassign_seat(
    event_id: int,
    payload: SeatReassignRequest,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    event = assert_organizer_owns_event(db, organizer, event_id)
    try:
        new_assign = reassign_seat(
            db,
            event_id=event.id,
            assignment_id=payload.assignment_id,
            target_seat_id=payload.target_seat_id,
            reason=payload.reason,
        )
    except SeatAllocationError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.message) from exc

    seat = db.query(Seat).filter(Seat.id == new_assign.seat_id).first()
    log_audit(
        db,
        "ORGANIZER",
        "REASSIGN_SEAT",
        event_id=event.id,
        actor_id=organizer.organizer_code,
        entity_type="seat_assignment",
        entity_id=str(new_assign.id),
        details={"target_seat_code": seat.seat_code if seat else None, "reason": payload.reason},
    )
    db.commit()
    return {
        "message": f"Reassigned {new_assign.occupant_name} to {seat.seat_code if seat else ''}",
        "assignment_id": new_assign.id,
        "seat_code": seat.seat_code if seat else None,
    }
