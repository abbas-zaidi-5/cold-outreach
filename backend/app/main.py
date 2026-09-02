"""
FastAPI application entry point.

Dev:  cd backend && uvicorn app.main:app --reload --port 8000
Prod: docker compose up
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import app.state as state
from app.config import BACKEND_DIR
from app.database import EmailRecord, RunRecord, SessionLocal, email_record_to_dict, init_db
from app.routers import emails, management, run

app = FastAPI(title="Cold Outreach API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(run.router)
app.include_router(emails.router)
app.include_router(management.router)


@app.on_event("startup")
async def startup():
    for d in ["state/uploads", "cache/apollo", "cache/research", "cache/emails", "output"]:
        (BACKEND_DIR / d).mkdir(parents=True, exist_ok=True)

    init_db()

    db = SessionLocal()
    try:
        last_run = (
            db.query(RunRecord)
            .filter(RunRecord.status == "complete")
            .order_by(RunRecord.created_at.desc())
            .first()
        )
        if last_run:
            state.current_run_id = last_run.id
            records = db.query(EmailRecord).filter(EmailRecord.run_id == last_run.id).all()
            state.emails = {r.id: email_record_to_dict(r) for r in records}
    finally:
        db.close()


# Serve built frontend (production / Docker)
_frontend_dist = BACKEND_DIR.parent / "frontend" / "dist"
if _frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
