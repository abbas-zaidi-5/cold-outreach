"""Background pipeline runner — executes in a daemon thread, emits SSE events."""
import asyncio
from datetime import datetime

import app.state as state
from app import config
from app.core.cache import set_offline
from app.database import EmailRecord, RunRecord, SessionLocal, email_record_to_dict
from app.models.domain import Company, CompanyResearch, EmailDraft
from app.services.apollo import fetch_contacts
from app.services.email_gen import generate_email
from app.services.research import research_company


def _minimal_research(company: Company) -> CompanyResearch:
    return CompanyResearch(
        company_id=company.id,
        company_name=company.name,
        summary=(
            company.description
            or f"{company.name} operates in the {company.industry or 'tech'} space."
        ),
        hook=f"I came across {company.name} and was interested in your work.",
        tech_notes="",
    )


def _draft_to_dict(draft: EmailDraft, run_id: str) -> dict:
    return {
        "id": draft.contact.apollo_id,
        "run_id": run_id,
        "full_name": draft.contact.full_name,
        "first_name": draft.contact.first_name,
        "email": draft.contact.email,
        "title": draft.contact.title,
        "linkedin_url": draft.contact.linkedin_url,
        "company_name": draft.company.name,
        "company_domain": draft.company.domain,
        "company_industry": draft.company.industry,
        "company_employee_count": draft.company.employee_count,
        "city": draft.contact.city,
        "state_loc": draft.contact.state,
        "country": draft.contact.country,
        "role_type": draft.role_type,
        "research_hook": draft.research.hook,
        "subject": draft.subject,
        "body": draft.body,
        "status": "pending",
        "sent_at": None,
        "created_at": datetime.utcnow().isoformat(),
    }


def _persist_emails(run_id: str, email_dicts: list[dict]):
    db = SessionLocal()
    try:
        for d in email_dicts:
            existing = db.query(EmailRecord).filter(EmailRecord.id == d["id"]).first()
            if existing:
                db.delete(existing)
                db.flush()
            record = EmailRecord(
                id=d["id"],
                run_id=run_id,
                full_name=d["full_name"],
                first_name=d["first_name"],
                email=d["email"],
                title=d["title"],
                linkedin_url=d.get("linkedin_url"),
                company_name=d["company_name"],
                company_domain=d.get("company_domain"),
                company_industry=d.get("company_industry"),
                company_employee_count=d.get("company_employee_count"),
                city=d.get("city"),
                state_loc=d.get("state_loc"),
                country=d.get("country"),
                role_type=d["role_type"],
                research_hook=d.get("research_hook", ""),
                subject=d["subject"],
                body=d["body"],
                status="pending",
            )
            db.add(record)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _update_email_in_db(email_id: str, **kwargs):
    db = SessionLocal()
    try:
        record = db.query(EmailRecord).filter(EmailRecord.id == email_id).first()
        if record:
            for k, v in kwargs.items():
                setattr(record, k, v)
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def run_pipeline(
    run_id: str,
    cfg: dict,
    resume_text: str,
    loop: asyncio.AbstractEventLoop,
):
    q = state.sse_queues[run_id]

    def emit(event: dict):
        loop.call_soon_threadsafe(q.put_nowait, event)

    def finish(event: dict):
        loop.call_soon_threadsafe(q.put_nowait, event)
        loop.call_soon_threadsafe(q.put_nowait, None)

    try:
        use_fixture = cfg.get("use_fixture", False)
        skip_research = cfg.get("skip_research", False)
        scrape = cfg.get("scrape_homepage", True)
        set_offline(False)

        # ── Step 1: contacts ──────────────────────────────────────────────────
        emit({"step": "contacts", "status": "running", "message": "Fetching contacts…"})

        contacts, companies = fetch_contacts(
            titles=cfg.get("titles") or None,
            locations=cfg.get("locations") or ["United States"],
            employee_ranges=cfg.get("employee_ranges") or ["51_200", "201_500"],
            industries=cfg.get("industries") or None,
            max_pages=cfg.get("max_pages", 1),
            use_fixture=use_fixture,
        )
        with_email = [c for c in contacts if c.email]

        # Optionally cap the number of companies (and their contacts)
        max_co = cfg.get("max_companies", 0)
        if max_co and max_co > 0:
            kept_ids = set(list(companies.keys())[:max_co])
            companies = {k: v for k, v in companies.items() if k in kept_ids}
            with_email = [c for c in with_email if c.company_id in kept_ids]

        emit({
            "step": "contacts",
            "status": "done",
            "message": f"{len(with_email)} contacts · {len(companies)} companies",
        })

        if not with_email:
            finish({"step": "error", "status": "error", "message": "No contacts with email found."})
            return

        # ── Step 2: research ──────────────────────────────────────────────────
        research_map: dict[str, CompanyResearch] = {}

        if skip_research:
            emit({"step": "research", "status": "skipped", "message": "Skipped"})
            for cid, co in companies.items():
                research_map[cid] = _minimal_research(co)
        else:
            total_co = len(companies)
            emit({
                "step": "research", "status": "running",
                "done": 0, "total": total_co, "message": "Starting research…",
            })
            for i, co in enumerate(companies.values()):
                emit({
                    "step": "research", "status": "running",
                    "done": i, "total": total_co, "message": f"Researching {co.name}…",
                })
                try:
                    research_map[co.id] = research_company(co, scrape_homepage=scrape)
                except Exception:
                    research_map[co.id] = _minimal_research(co)
                emit({
                    "step": "research", "status": "running",
                    "done": i + 1, "total": total_co, "message": f"Researched {co.name}",
                })
            emit({
                "step": "research", "status": "done",
                "done": total_co, "total": total_co,
                "message": f"{total_co} companies researched",
            })

        # ── Step 3: generate emails ───────────────────────────────────────────
        total_c = len(with_email)
        emit({
            "step": "emails", "status": "running",
            "done": 0, "total": total_c, "message": "Generating emails…",
        })
        drafts: list[dict] = []

        for i, contact in enumerate(with_email):
            company = companies.get(contact.company_id)
            if not company:
                continue
            research = research_map.get(contact.company_id, _minimal_research(company))
            emit({
                "step": "emails", "status": "running",
                "done": i, "total": total_c,
                "message": f"Writing email for {contact.full_name}…",
            })
            try:
                draft = generate_email(contact, company, research, resume_text)
                drafts.append(_draft_to_dict(draft, run_id))
            except Exception:
                pass
            emit({
                "step": "emails", "status": "running",
                "done": i + 1, "total": total_c,
                "message": f"Wrote email for {contact.full_name}",
            })

        emit({
            "step": "emails", "status": "done",
            "done": len(drafts), "total": total_c,
            "message": f"{len(drafts)} emails generated",
        })

        # ── Persist to DB ─────────────────────────────────────────────────────
        _persist_emails(run_id, drafts)

        db = SessionLocal()
        try:
            run_rec = db.query(RunRecord).filter(RunRecord.id == run_id).first()
            if run_rec:
                run_rec.status = "complete"
                run_rec.email_count = len(drafts)
                run_rec.completed_at = datetime.utcnow()
                db.commit()
        finally:
            db.close()

        state.emails = {d["id"]: d for d in drafts}
        state.current_run_id = run_id
        state.run_status[run_id] = "complete"

        finish({
            "step": "complete",
            "status": "done",
            "message": f"{len(drafts)} emails ready",
        })

    except Exception as exc:
        state.run_status[run_id] = "error"
        db = SessionLocal()
        try:
            run_rec = db.query(RunRecord).filter(RunRecord.id == run_id).first()
            if run_rec:
                run_rec.status = "error"
                db.commit()
        finally:
            db.close()
        finish({"step": "error", "status": "error", "message": str(exc)})
