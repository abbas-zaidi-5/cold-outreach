from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

import app.state as state
from app.config import BACKEND_DIR
from app.core.resume import parse_resume
from app.database import EmailRecord, RunRecord, get_db

router = APIRouter(prefix="/api")

UPLOADS_DIR = BACKEND_DIR / "state" / "uploads"


@router.get("/state")
async def get_state():
    if not state.current_run_id:
        return None
    return {
        "run_id": state.current_run_id,
        "status": state.run_status.get(state.current_run_id, "complete"),
        "emails": list(state.emails.values()),
    }


@router.post("/state/clear")
async def clear_state():
    state.emails = {}
    state.current_run_id = None
    return {"ok": True}


@router.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOADS_DIR / "resume.pdf"
    dest.write_bytes(await file.read())
    try:
        text = parse_resume(str(dest))
        return {"ok": True, "chars": len(text), "filename": file.filename}
    except Exception as e:
        raise HTTPException(400, f"Could not parse resume: {e}")


@router.get("/history")
async def get_history(db: Session = Depends(get_db)):
    runs = db.query(RunRecord).order_by(RunRecord.created_at.desc()).limit(50).all()
    result = []
    for run in runs:
        sent_count = (
            db.query(EmailRecord)
            .filter(EmailRecord.run_id == run.id, EmailRecord.status == "sent")
            .count()
        )
        result.append({
            "run_id": run.id,
            "status": run.status,
            "email_count": run.email_count,
            "sent_count": sent_count,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        })
    return result
