# ShaadiShield AI

**AI-Powered Smart Wedding Guest Management & Real-Time Communication Platform**

ShaadiShield AI is a full-stack web application built with **React + TypeScript + Vite + Tailwind CSS** on the frontend and **FastAPI + SQLAlchemy + WebSockets + SQLite (PostgreSQL-compatible)** on the backend.

## Operating Modes

- **LOCAL DEMO MODE (`APP_MODE=LOCAL_DEMO`, default):** Works immediately with zero paid credentials. Uses SQLite, local audio storage (`uploads/`), local WebSockets, clearly-labeled demo transcription/translation fallbacks, and manual weather input.
- **AWS MODE (`APP_MODE=AWS`):** Switches backend adapters via environment variables (see `.env.example`) to Amazon Aurora PostgreSQL, S3, Transcribe, Translate, SQS, SNS, and Cognito.

## Quick Start

### 1. Backend (FastAPI)

```powershell
cd C:\shaadishield-ai\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs: `http://localhost:8000/docs`

### 2. Seed Demo Data (runs automatically on startup, or manually)

```powershell
C:\shaadishield-ai\backend\.venv\Scripts\python.exe C:\shaadishield-ai\scripts\seed.py
```

### 3. Frontend (React + Vite)

```powershell
cd C:\shaadishield-ai\frontend
npm run dev
```

App URL: `http://localhost:5173`

## Demo Credentials & URLs

- **Organizer Login:** `organizer@shaadishield.com` / `Demo@12345`
- **Demo Event:** `EVT1001` — *Arun & Priya Wedding* (10 tables × 10 seats = 100 capacity, 15 seeded guests)
- **Demo Guest QR Registration URL:** `http://localhost:5173/register/demo-qr-evt1001-arun-priya`

## Automated Tests

```powershell
C:\shaadishield-ai\backend\.venv\Scripts\python.exe -m pytest C:\shaadishield-ai\backend\tests\test_shaadishield.py -v
```
