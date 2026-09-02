"""
Role-aware email generation via OpenAI.
Cached per (contact_id + resume_hash) — re-running with the same resume
replays instantly; changing your resume invalidates all email caches.
"""
import json

from openai import OpenAI

from app import config
from app.core.cache import cached_call, resume_hash
from app.models.domain import Company, CompanyResearch, Contact, EmailDraft

ROLE_PATTERNS: dict[str, list[str]] = {
    "CEO": [
        "ceo", "chief executive", "founder", "co-founder", "cofounder",
        "president", "managing director", "owner",
    ],
    "CTO": [
        "cto", "chief technology", "chief technical",
        "vp of engineering", "vp engineering", "head of engineering",
        "director of engineering", "engineering director",
    ],
    "HR": [
        "hr", "human resources", "recruiter", "talent acquisition",
        "talent partner", "talent", "people ops", "people operations",
        "head of people", "people &", "& people", "chro", "chief people",
    ],
}

ROLE_GUIDANCE: dict[str, str] = {
    "CEO": (
        "The recipient is a CEO or founder. Angle: strong engineers directly drive "
        "product velocity and competitive position. Reference their company stage or "
        "mission. Peer-to-peer tone — not a job-seeker to gatekeeper."
    ),
    "CTO": (
        "The recipient is a CTO or engineering leader. Angle: technical depth and "
        "specific skills that match their stack or engineering challenges. Show you "
        "understand the tradeoffs at their scale. Engineer-to-engineer tone."
    ),
    "HR": (
        "The recipient is HR or a recruiter. Angle: make their job easy — clear skills "
        "summary, culture signal, easy to forward to a hiring manager. Professional "
        "and warm, not technical jargon."
    ),
    "General": (
        "Balanced mix: brief technical credentials + business/product impact. "
        "Adaptable professional tone."
    ),
}


def detect_role(title: str | None) -> str:
    if not title:
        return "General"
    t = title.lower()
    # Split into word tokens for exact-token matching of short acronyms
    tokens = set(t.replace("&", " ").replace("/", " ").replace(",", " ").split())
    for role, patterns in ROLE_PATTERNS.items():
        for p in patterns:
            # Single-word pattern: must match a whole token (avoids "cto" in "director")
            # Multi-word pattern: substring match is fine (specific enough)
            if " " in p:
                if p in t:
                    return role
            else:
                if p in tokens:
                    return role
    return "General"


def generate_email(
    contact: Contact,
    company: Company,
    research: CompanyResearch,
    resume_text: str,
) -> EmailDraft:
    role_type = detect_role(contact.title)
    r_hash = resume_hash(resume_text)
    cache_key = f"{contact.apollo_id}_{r_hash}"

    def _call() -> dict:
        client = OpenAI(api_key=config.OPENAI_API_KEY)

        prompt = f"""You are writing a cold outreach email for a software engineering job application.

CANDIDATE PROFILE (from resume):
{resume_text[:3500]}

RECIPIENT:
Name: {contact.first_name} {contact.last_name}
Title: {contact.title or "unknown"}
Company: {company.name}
Industry: {company.industry or "unknown"}
Company size: ~{company.employee_count or "unknown"} employees

COMPANY RESEARCH:
{research.summary}
Email hook: {research.hook}
Engineering context: {research.tech_notes}

ROLE GUIDANCE:
{ROLE_GUIDANCE[role_type]}

RULES:
- Subject line: specific to this company, not generic ("re: your engineering team" is bad)
- 3–4 short paragraphs, total body under 200 words
- Open with the hook — reference something real about them
- Tie their context to 1–2 of the candidate's most relevant specific skills
- Close with one low-friction ask (15-min intro call)
- No filler openers ("I hope this finds you well", "I'm reaching out because")
- Prose only — no bullet lists in the email body
- Confident tone, not desperate or grovelling

Return ONLY valid JSON: {{"subject": "...", "body": "..."}}"""

        resp = client.chat.completions.create(
            model=config.OPENAI_EMAIL_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.85,
        )
        return json.loads(resp.choices[0].message.content)

    data = cached_call("emails", cache_key, _call)

    return EmailDraft(
        contact=contact,
        company=company,
        research=research,
        role_type=role_type,
        subject=data.get("subject", "(no subject)"),
        body=data.get("body", ""),
    )
