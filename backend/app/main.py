from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database.session import SessionLocal, init_db
from app.database.seed import seed_demo_data
from app.api import auth, events, guests, seats, communications, voice, weather, attendance, reports, ws

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ShaadiShield AI API",
    description="AI-Powered Smart Wedding Guest Management & Real-Time Communication Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(events.router)
app.include_router(guests.router)
app.include_router(seats.router)
app.include_router(communications.router)
app.include_router(voice.router)
app.include_router(weather.router)
app.include_router(attendance.router)
app.include_router(reports.router)
app.include_router(ws.router)


@app.get("/")
def root():
    return {
        "service": "ShaadiShield AI Backend",
        "mode": settings.app_mode,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok", "mode": settings.app_mode}
