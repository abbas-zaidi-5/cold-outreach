import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import app.state as state
from app import config
from app.config import BACKEND_DIR
from app.models.domain import Company, CompanyResearch, Contact, EmailDraft
from app.pipeline import _update_email_in_db
from app.services.sender import send_via_sendgrid

router = APIRouter(prefix="/api")

STATE_DIR = BACKEND_DIR / "state"


class EmailUpdate(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None


@router.get("/emails")
async def get_emails():
    return list(state.emails.values())


@router.put("/emails/{email_id}")
async def update_email(email_id: str, update: EmailUpdate):
    if email_id not in state.emails:
        raise HTTPException(404, "Email not found")
    if update.subject is not None:
        state.emails[email_id]["subject"] = update.subject
    if update.body is not None:
        state.emails[email_id]["body"] = update.body
    kwargs = {}
    if update.subject is not None:
        kwargs["subject"] = update.subject
    if update.body is not None:
        kwargs["body"] = update.body
    if kwargs:
        _update_email_in_db(email_id, **kwargs)
    return state.emails[email_id]


@router.post("/emails/{email_id}/approve")
async def approve_email(email_id: str):
    if email_id not in state.emails:
        raise HTTPException(404, "Email not found")
    state.emails[email_id]["status"] = "approved"
    _update_email_in_db(email_id, status="approved")
    return state.emails[email_id]


@router.post("/emails/{email_id}/skip")
async def skip_email(email_id: str):
    if email_id not in state.emails:
        raise HTTPException(404, "Email not found")
    state.emails[email_id]["status"] = "skipped"
    _update_email_in_db(email_id, status="skipped")
    return state.emails[email_id]


@router.post("/emails/{email_id}/unskip")
async def unskip_email(email_id: str):
    if email_id not in state.emails:
        raise HTTPException(404, "Email not found")
    state.emails[email_id]["status"] = "pending"
    _update_email_in_db(email_id, status="pending")
    return state.emails[email_id]


@router.post("/send")
async def send_emails():
    approved = [e for e in state.emails.values() if e["status"] == "approved"]
    if not approved:
        raise HTTPException(400, "No approved emails to send")
    if not config.SENDGRID_API_KEY:
        raise HTTPException(400, "SENDGRID_API_KEY not configured in .env")

    results = []
    for d in approved:
        contact = Contact(
            apollo_id=d["id"],
            first_name=d["first_name"],
            last_name=d["full_name"].replace(d["first_name"], "").strip(),
            email=d["email"],
            title=d["title"],
            linkedin_url=d.get("linkedin_url"),
            company_id="",
            company_name=d["company_name"],
            company_domain=d.get("company_domain"),
            city=d.get("city"),
            state=d.get("state_loc"),
            country=d.get("country"),
        )
        company = Company(
            id="", name=d["company_name"],
            domain=d.get("company_domain"),
            description=None,
            industry=d.get("company_industry"),
            employee_count=d.get("company_employee_count"),
        )
        research = CompanyResearch(
            company_id="", company_name=d["company_name"],
            summary="", hook=d.get("research_hook", ""), tech_notes="",
        )
        draft = EmailDraft(
            contact=contact, company=company, research=research,
            role_type=d["role_type"],
            subject=d["subject"],
            body=d["body"],
            status="approved",
        )
        ok = send_via_sendgrid(draft)
        if ok:
            now = datetime.utcnow()
            state.emails[d["id"]]["status"] = "sent"
            state.emails[d["id"]]["sent_at"] = now.isoformat()
            _update_email_in_db(d["id"], status="sent", sent_at=now)
        results.append({"id": d["id"], "email": d["email"], "sent": ok})

    return {"results": results, "sent": sum(1 for r in results if r["sent"])}


@router.get("/export")
async def export_emails():
    exportable = [e for e in state.emails.values() if e["status"] in ("approved", "sent")]
    if not exportable:
        raise HTTPException(400, "No approved or sent emails to export")
    out = STATE_DIR / "export.json"
    out.write_text(json.dumps(exportable, indent=2))
    return FileResponse(str(out), filename="approved_emails.json", media_type="application/json")
