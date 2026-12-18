from typing import Optional
from sqlalchemy.orm import Session
from app.models.entities import AuditLog


def log_audit(
    db: Session,
    actor_role: str,
    action: str,
    event_id: Optional[int] = None,
    actor_id: Optional[str] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    details: Optional[dict] = None,
):
    entry = AuditLog(
        event_id=event_id,
        actor_role=actor_role,
        actor_id=str(actor_id) if actor_id is not None else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details or {},
    )
    db.add(entry)
    db.flush()
