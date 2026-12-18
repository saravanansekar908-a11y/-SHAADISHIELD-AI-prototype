from datetime import datetime, timezone
from threading import Lock
from typing import List, Optional, Tuple
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.entities import Event, Guest, GuestMember, SeatingTable, Seat, SeatAssignment

# Process-level lock used alongside DB transactions to guarantee strict serialization
# when SQLite runs under concurrent threads. On PostgreSQL, row-level locks handle cross-process safety.
_allocation_lock = Lock()


class SeatAllocationError(Exception):
    def __init__(self, message: str, available: int = 0, requested: int = 0):
        super().__init__(message)
        self.message = message
        self.available = available
        self.requested = requested


def initialize_event_seating(db: Session, event: Event) -> int:
    """Create tables and seats for a newly created event."""
    created = 0
    for t_num in range(1, event.num_tables + 1):
        zone = "VIP Stage Front" if t_num <= max(2, event.num_tables // 5) else "Main Hall"
        table = SeatingTable(
            event_id=event.id,
            table_number=t_num,
            table_label=f"Table {t_num:02d}",
            capacity=event.seats_per_table,
            zone=zone,
        )
        db.add(table)
        db.flush()

        for s_num in range(1, event.seats_per_table + 1):
            seat = Seat(
                event_id=event.id,
                table_id=table.id,
                seat_number=s_num,
                seat_code=f"T{t_num:02d}-S{s_num:02d}",
                status="AVAILABLE",
            )
            db.add(seat)
            created += 1
    db.flush()
    return created


def _find_consecutive_block(seats: List[Seat], count: int) -> Optional[List[Seat]]:
    """Find `count` consecutive available seats sorted by seat_number."""
    if len(seats) < count:
        return None
    sorted_seats = sorted(seats, key=lambda s: s.seat_number)
    run: List[Seat] = []
    for seat in sorted_seats:
        if not run or seat.seat_number == run[-1].seat_number + 1:
            run.append(seat)
            if len(run) == count:
                return run
        else:
            run = [seat]
    return None


def _select_seats(db: Session, event_id: int, count: int) -> Tuple[List[Seat], int]:
    """
    Selection priority:
    1. Consecutive seats at a single table (preferring the first table with a fit).
    2. Any seats at a single table.
    3. Split across the fewest tables if no single table can fit the whole group.
    """
    tables = (
        db.query(SeatingTable)
        .filter(SeatingTable.event_id == event_id)
        .order_by(SeatingTable.table_number.asc())
        .all()
    )

    is_pg = db.bind and db.bind.dialect.name == "postgresql"
    seat_query = db.query(Seat).filter(
        and_(Seat.event_id == event_id, Seat.status == "AVAILABLE")
    )
    if is_pg:
        seat_query = seat_query.with_for_update()

    available_seats = seat_query.order_by(Seat.table_id.asc(), Seat.seat_number.asc()).all()
    total_available = len(available_seats)
    if total_available < count:
        return [], total_available

    by_table: dict[int, List[Seat]] = {}
    for seat in available_seats:
        by_table.setdefault(seat.table_id, []).append(seat)

    # Pass 1: consecutive seats at the same table
    for table in tables:
        table_seats = by_table.get(table.id, [])
        block = _find_consecutive_block(table_seats, count)
        if block:
            return block, total_available

    # Pass 2: non-consecutive seats at the same table
    for table in tables:
        table_seats = by_table.get(table.id, [])
        if len(table_seats) >= count:
            return table_seats[:count], total_available

    # Pass 3: split across tables with the most available seats first
    ranked_tables = sorted(by_table.values(), key=lambda lst: len(lst), reverse=True)
    chosen: List[Seat] = []
    for lst in ranked_tables:
        for seat in lst:
            chosen.append(seat)
            if len(chosen) == count:
                return chosen, total_available
    return [], total_available


def allocate_seats_for_guest(
    db: Session,
    event: Event,
    guest: Guest,
    members: List[GuestMember],
    assigned_by: str = "AUTO",
) -> List[SeatAssignment]:
    """Atomically allocate one individual seat per confirmed attendee."""
    if guest.status not in ("CONFIRMED", "CHECKED_IN"):
        raise SeatAllocationError("Seats can only be allocated for confirmed guests.")

    needed = len(members)
    if needed <= 0:
        raise SeatAllocationError("Attendee count must be at least 1.")

    with _allocation_lock:
        # Release guard: prevent silent double-allocation
        existing_active = (
            db.query(SeatAssignment)
            .filter(
                SeatAssignment.guest_id == guest.id,
                SeatAssignment.is_active == True,  # noqa: E712
            )
            .count()
        )
        if existing_active > 0:
            return (
                db.query(SeatAssignment)
                .filter(
                    SeatAssignment.guest_id == guest.id,
                    SeatAssignment.is_active == True,  # noqa: E712
                )
                .order_by(SeatAssignment.id.asc())
                .all()
            )

        selected_seats, total_available = _select_seats(db, event.id, needed)
        if len(selected_seats) < needed:
            raise SeatAllocationError(
                f"Insufficient seats available. Requested {needed}, only {total_available} available.",
                available=total_available,
                requested=needed,
            )

        seat_status = "OCCUPIED" if guest.status == "CHECKED_IN" else "RESERVED"
        assignments: List[SeatAssignment] = []
        now = datetime.now(timezone.utc)

        for member, seat in zip(members, selected_seats):
            # Atomic conditional update to ensure seat was not grabbed concurrently
            updated = (
                db.query(Seat)
                .filter(Seat.id == seat.id, Seat.status == "AVAILABLE")
                .update({"status": seat_status}, synchronize_session="fetch")
            )
            if updated != 1:
                db.rollback()
                raise SeatAllocationError("A seat conflict occurred during allocation. Please retry.")

            assignment = SeatAssignment(
                event_id=event.id,
                guest_id=guest.id,
                guest_member_id=member.id,
                table_id=seat.table_id,
                seat_id=seat.id,
                occupant_name=member.member_name,
                is_active=True,
                assigned_by=assigned_by,
                assigned_at=now,
            )
            db.add(assignment)
            assignments.append(assignment)

        db.flush()
        return assignments


def release_seats_for_guest(db: Session, guest_id: int, reason: str = "Released") -> int:
    """Release all active seat assignments for a guest while keeping assignment history."""
    with _allocation_lock:
        active = (
            db.query(SeatAssignment)
            .filter(
                SeatAssignment.guest_id == guest_id,
                SeatAssignment.is_active == True,  # noqa: E712
            )
            .all()
        )
        now = datetime.now(timezone.utc)
        for a in active:
            a.is_active = False
            a.released_at = now
            a.notes = reason
            seat = db.query(Seat).filter(Seat.id == a.seat_id).first()
            if seat:
                seat.status = "AVAILABLE"
        db.flush()
        return len(active)


def reassign_seat(
    db: Session,
    event_id: int,
    assignment_id: int,
    target_seat_id: int,
    reason: str = "Manual reassignment by organizer",
) -> SeatAssignment:
    """Move a guest member from their current seat to an available target seat."""
    with _allocation_lock:
        current = (
            db.query(SeatAssignment)
            .filter(
                SeatAssignment.id == assignment_id,
                SeatAssignment.event_id == event_id,
                SeatAssignment.is_active == True,  # noqa: E712
            )
            .first()
        )
        if not current:
            raise SeatAllocationError("Active seat assignment not found.")

        if current.seat_id == target_seat_id:
            return current

        target_seat = (
            db.query(Seat)
            .filter(Seat.id == target_seat_id, Seat.event_id == event_id)
            .first()
        )
        if not target_seat:
            raise SeatAllocationError("Target seat not found in this event.")
        if target_seat.status != "AVAILABLE":
            raise SeatAllocationError(f"Target seat {target_seat.seat_code} is not available.")

        old_seat = db.query(Seat).filter(Seat.id == current.seat_id).first()
        new_status = old_seat.status if old_seat else "RESERVED"
        now = datetime.now(timezone.utc)

        # Mark old assignment inactive (history preserved)
        current.is_active = False
        current.released_at = now
        current.notes = reason
        if old_seat:
            old_seat.status = "AVAILABLE"

        target_seat.status = new_status
        new_assignment = SeatAssignment(
            event_id=event_id,
            guest_id=current.guest_id,
            guest_member_id=current.guest_member_id,
            table_id=target_seat.table_id,
            seat_id=target_seat.id,
            occupant_name=current.occupant_name,
            is_active=True,
            assigned_by="MANUAL",
            notes=reason,
            assigned_at=now,
        )
        db.add(new_assignment)
        db.flush()
        return new_assignment
