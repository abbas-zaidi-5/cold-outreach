"""
Email sender — two modes:
  preview (default): prints to terminal + saves approved drafts to output/
  --send: dispatches via SendGrid (requires SENDGRID_API_KEY, FROM_EMAIL, FROM_NAME)
"""
import json
from datetime import datetime
from pathlib import Path

from rich.console import Console

import config
from models import EmailDraft

console = Console()


def save_output(drafts: list[EmailDraft]) -> Path:
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = config.OUTPUT_DIR / f"emails_{ts}.json"

    rows = [
        {
            "to_name": d.contact.full_name,
            "to_email": d.contact.email,
            "to_title": d.contact.title,
            "company": d.company.name,
            "role_type": d.role_type,
            "subject": d.subject,
            "body": d.body,
            "status": d.status,
        }
        for d in drafts
    ]
    out.write_text(json.dumps(rows, indent=2))
    return out


def send_via_sendgrid(draft: EmailDraft) -> bool:
    missing = [
        k for k in ("SENDGRID_API_KEY", "FROM_EMAIL", "FROM_NAME")
        if not getattr(config, k)
    ]
    if missing:
        console.print(f"[red]Missing SendGrid config: {', '.join(missing)}[/red]")
        return False

    try:
        import sendgrid
        from sendgrid.helpers.mail import Content, Email, Mail, To

        sg = sendgrid.SendGridAPIClient(api_key=config.SENDGRID_API_KEY)
        mail = Mail(
            from_email=Email(config.FROM_EMAIL, config.FROM_NAME),
            to_emails=To(draft.contact.email, draft.contact.full_name),
            subject=draft.subject,
            plain_text_content=Content("text/plain", draft.body),
        )
        resp = sg.client.mail.send.post(request_body=mail.get())
        return resp.status_code in (200, 202)
    except Exception as e:
        console.print(f"[red]SendGrid error: {e}[/red]")
        return False
