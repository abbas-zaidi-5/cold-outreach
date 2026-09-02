import asyncio
import json
import threading
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import app.state as state
from app.config import BACKEND_DIR
from app.core.resume import parse_resume
from app.database import RunRecord, SessionLocal
from app.pipeline import run_pipeline

router = APIRouter(prefix="/api")

UPLOADS_DIR = BACKEND_DIR / "state" / "uploads"


class RunConfig(BaseModel):
    use_fixture: bool = False
    skip_research: bool = False
    scrape_homepage: bool = True
    max_pages: int = 1
    max_companies: int = 0  # 0 = no limit
    locations: list[str] = ["United States"]
    employee_ranges: list[str] = ["51_200", "201_500"]
    industries: list[str] = []
    titles: list[str] = []


@router.post("/run")
async def start_run(cfg: RunConfig):
    resume_path = UPLOADS_DIR / "resume.pdf"
    if not resume_path.exists():
        raise HTTPException(400, "No resume uploaded. Please upload your resume first.")

    resume_text = parse_resume(str(resume_path))
    run_id = str(uuid.uuid4())[:8]

    db = SessionLocal()
    try:
        db.add(RunRecord(id=run_id, config=cfg.dict(), status="running"))
        db.commit()
    finally:
        db.close()

    state.current_run_id = run_id
    state.emails = {}
    state.run_status[run_id] = "running"
    state.sse_queues[run_id] = asyncio.Queue()

    loop = asyncio.get_event_loop()
    threading.Thread(
        target=run_pipeline,
        args=(run_id, cfg.dict(), resume_text, loop),
        daemon=True,
    ).start()

    return {"run_id": run_id}


@router.get("/run/{run_id}/stream")
async def stream_progress(run_id: str):
    q = state.sse_queues.get(run_id)
    if not q:
        raise HTTPException(404, "Run not found or already complete")

    async def generator():
        try:
            while True:
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
                    continue
                if event is None:
                    yield "data: {\"done\": true}\n\n"
                    break
                yield f"data: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            # Remove queue so any reconnect attempt gets 404 instead of hanging
            state.sse_queues.pop(run_id, None)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
