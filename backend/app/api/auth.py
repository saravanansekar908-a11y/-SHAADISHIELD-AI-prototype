import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models.entities import Organizer
from app.schemas.api_schemas import LoginRequest, RegisterOrganizerRequest, OrganizerProfileUpdate
from app.middleware.auth import (
    hash_password,
    verify_password,
    create_organizer_token,
    get_current_organizer,
)
from app.middleware.rate_limit import rate_limiter, client_ip
from app.services.audit import log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_organizer(org: Organizer) -> dict:
    return {
        "id": org.id,
        "organizer_code": org.organizer_code,
        "full_name": org.full_name,
        "email": org.email,
        "phone": org.phone,
        "company_name": org.company_name,
        "is_active": org.is_active,
        "role": "ORGANIZER",
        "created_at": org.created_at.isoformat() if org.created_at else None,
    }


@router.post("/login")
def login_organizer(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"login:{client_ip(request)}", settings.rate_limit_login_per_min, 60)
    email = payload.email.strip().lower()
    organizer = db.query(Organizer).filter(Organizer.email == email).first()
    if not organizer or not verify_password(payload.password, organizer.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not organizer.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")

    token = create_organizer_token(organizer)
    log_audit(db, "ORGANIZER", "LOGIN", actor_id=organizer.organizer_code, entity_type="organizer", entity_id=str(organizer.id))
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "organizer": _serialize_organizer(organizer),
        "app_mode": settings.app_mode,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_organizer(payload: RegisterOrganizerRequest, request: Request, db: Session = Depends(get_db)):
    rate_limiter.check(f"org_reg:{client_ip(request)}", settings.rate_limit_login_per_min, 60)
    email = payload.email.strip().lower()
    existing = db.query(Organizer).filter(Organizer.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An organizer with this email already exists")

    organizer = Organizer(
        organizer_code=f"ORG{secrets.randbelow(8999) + 1000}",
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone,
        company_name=payload.company_name,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(organizer)
    db.flush()
    token = create_organizer_token(organizer)
    log_audit(db, "ORGANIZER", "REGISTER_ORGANIZER", actor_id=organizer.organizer_code, entity_type="organizer", entity_id=str(organizer.id))
    db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "organizer": _serialize_organizer(organizer),
    }


@router.get("/me")
def get_me(organizer: Organizer = Depends(get_current_organizer)):
    return {
        "organizer": _serialize_organizer(organizer),
        "app_mode": settings.app_mode,
    }


@router.put("/me")
def update_me(
    payload: OrganizerProfileUpdate,
    organizer: Organizer = Depends(get_current_organizer),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        organizer.full_name = payload.full_name.strip()
    if payload.phone is not None:
        organizer.phone = payload.phone.strip()
    if payload.company_name is not None:
        organizer.company_name = payload.company_name.strip()
    log_audit(db, "ORGANIZER", "UPDATE_PROFILE", actor_id=organizer.organizer_code, entity_type="organizer", entity_id=str(organizer.id))
    db.commit()
    return {"organizer": _serialize_organizer(organizer)}
