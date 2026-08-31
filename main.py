#!/usr/bin/env python3
"""
Cold outreach pipeline
  Apollo → Company research → Personalized email → Interactive review → Send

Quick start — fixture data, skip LLM research (truly zero API credits):
  python main.py --fixture --skip-research --resume ~/Documents/resume.pdf

First full run — populate all caches (Apollo + research + emails):
  python main.py --fixture --resume ~/Documents/resume.pdf

All subsequent runs — replay entirely from cache:
  python main.py --fixture --resume ~/Documents/resume.pdf --offline

First real Apollo run — fetches live contacts, caches everything:
  python main.py --resume ~/Documents/resume.pdf --max-pages 1

Send approved emails via SendGrid:
  python main.py --resume ~/Documents/resume.pdf --offline --send
"""
import argparse
import sys

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

import cache_store
import config
from apollo_client import fetch_contacts
from email_generator import generate_email
from models import Company, CompanyResearch
from research import research_company
from resume_parser import parse_resume
from reviewer import review_draft
from sender import save_output, send_via_sendgrid

console = Console()


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Cold outreach: Apollo → Research → Email → Review → Send",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Input
    p.add_argument("--resume", default="~/Documents/resume.pdf",
                   help="Path to your resume (PDF or .txt). Default: ~/Documents/resume.pdf")
    p.add_argument("--fixture", action="store_true",
                   help="Use bundled sample Apollo data (no Apollo API call)")

    # Apollo filters (ignored when --fixture)
    p.add_argument("--max-pages", type=int, default=1,
                   help="Apollo pages to fetch (100 contacts/page). Default: 1")
    p.add_argument("--titles", nargs="+", help="Job titles to target (overrides built-in list)")
    p.add_argument("--locations", nargs="+", default=["United States"],
                   help="Target locations. Default: United States")
    p.add_argument("--industries", nargs="+",
                   help="Industry keywords (e.g. 'software' 'logistics')")
    p.add_argument("--employee-ranges", nargs="+", default=["51_200", "201_500"],
                   help="Employee count buckets. Default: 51_200 201_500")

    # Research
    p.add_argument("--no-scrape", action="store_true",
                   help="Skip homepage scraping (faster, less context for LLM)")
    p.add_argument("--skip-research", action="store_true",
                   help="Skip company research entirely (uses Apollo description only)")

    # Cache / credit control
    p.add_argument("--offline", action="store_true",
                   help="Cache-only mode: fail loudly on any API cache miss")

    # Sending
    p.add_argument("--send", action="store_true",
                   help="Send approved emails via SendGrid (default: preview only)")

    return p.parse_args()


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


def main() -> None:
    args = parse_args()

    cache_store.set_offline(args.offline)
    if args.offline:
        console.print("[dim]Offline mode — using cached responses only[/dim]")

    # ── 1. Resume ─────────────────────────────────────────────────────────────
    console.print(f"\n[bold]1. Resume[/bold]  {args.resume}")
    try:
        resume_text = parse_resume(args.resume)
        console.print(f"   [green]✓[/green] {len(resume_text):,} characters loaded")
    except FileNotFoundError as e:
        console.print(f"   [red]✗ {e}[/red]")
        sys.exit(1)

    # ── 2. Contacts ───────────────────────────────────────────────────────────
    source = "fixture" if args.fixture else "Apollo"
    console.print(f"\n[bold]2. Contacts[/bold]  [{source}]")

    try:
        contacts, companies = fetch_contacts(
            titles=args.titles,
            locations=args.locations,
            employee_ranges=args.employee_ranges,
            industries=args.industries,
            max_pages=args.max_pages,
            use_fixture=args.fixture,
        )
    except cache_store.CacheMissError as e:
        console.print(f"   [red]✗ {e}[/red]")
        sys.exit(1)

    with_email = [c for c in contacts if c.email]
    console.print(
        f"   [green]✓[/green] {len(contacts)} contacts · "
        f"{len(with_email)} with email · "
        f"{len(companies)} companies"
    )

    if not with_email:
        console.print("[yellow]No contacts with email found. Check your Apollo plan / filters.[/yellow]")
        sys.exit(0)

    # ── 3. Company research ───────────────────────────────────────────────────
    console.print(f"\n[bold]3. Research[/bold]  {len(companies)} companies")
    research_map: dict[str, CompanyResearch] = {}

    if args.skip_research:
        console.print("   [dim]Skipped (--skip-research)[/dim]")
        for cid, co in companies.items():
            research_map[cid] = _minimal_research(co)
    else:
        with Progress(SpinnerColumn(), TextColumn("   {task.description}"), transient=True) as prog:
            task = prog.add_task("", total=len(companies))
            for company in companies.values():
                prog.update(task, description=f"Researching {company.name}…")
                try:
                    research_map[company.id] = research_company(
                        company, scrape_homepage=not args.no_scrape
                    )
                except cache_store.CacheMissError as e:
                    console.print(f"\n   [red]✗ {e}[/red]")
                    sys.exit(1)
                except Exception as e:
                    console.print(f"\n   [yellow]⚠ {company.name}: {e} — using fallback[/yellow]")
                    research_map[company.id] = _minimal_research(company)
                prog.advance(task)

        cached = sum(
            1 for cid in companies
            if (config.CACHE_DIR / "research" / f"{cid}.json").exists()
        )
        console.print(f"   [green]✓[/green] {len(research_map)} researched  ({cached} from cache)")

    # ── 4. Generate emails ────────────────────────────────────────────────────
    console.print(f"\n[bold]4. Email generation[/bold]  {len(with_email)} contacts")
    drafts = []

    with Progress(SpinnerColumn(), TextColumn("   {task.description}"), transient=True) as prog:
        task = prog.add_task("", total=len(with_email))
        for contact in with_email:
            company = companies.get(contact.company_id)
            if not company:
                prog.advance(task)
                continue
            research = research_map.get(contact.company_id, _minimal_research(company))
            prog.update(task, description=f"{contact.full_name} @ {company.name}…")
            try:
                draft = generate_email(contact, company, research, resume_text)
                drafts.append(draft)
            except cache_store.CacheMissError as e:
                console.print(f"\n   [red]✗ {e}[/red]")
                sys.exit(1)
            except Exception as e:
                console.print(f"\n   [yellow]⚠ {contact.full_name}: {e}[/yellow]")
            prog.advance(task)

    console.print(f"   [green]✓[/green] {len(drafts)} drafts ready")

    # ── 5. Interactive review ─────────────────────────────────────────────────
    console.print(f"\n[bold]5. Review[/bold]  {len(drafts)} emails\n")
    approved: list = []

    for i, draft in enumerate(drafts, 1):
        result = review_draft(draft, i, len(drafts))
        draft.status = result
        if result in ("approved", "edited"):
            approved.append(draft)
        elif result == "quit":
            console.print("\n[yellow]Stopped at user request.[/yellow]")
            break

    reviewed = i if drafts else 0
    console.print(
        f"\n[bold]Review done:[/bold] {len(approved)} approved out of {reviewed} reviewed"
    )

    if not approved:
        console.print("[yellow]Nothing to send.[/yellow]")
        return

    # ── 6. Save + send ────────────────────────────────────────────────────────
    out_file = save_output(approved)
    console.print(f"\n[green]✓[/green] Saved → {out_file}")

    if args.send:
        console.print(f"\n[bold]6. Sending[/bold]  {len(approved)} emails via SendGrid")
        sent = failed = 0
        for draft in approved:
            if send_via_sendgrid(draft):
                sent += 1
                console.print(f"   [green]✓[/green] → {draft.contact.email}")
            else:
                failed += 1
                console.print(f"   [red]✗[/red] → {draft.contact.email}")
        console.print(f"\n   Sent: {sent}  Failed: {failed}")
    else:
        console.print(
            "\n[dim]Preview mode — emails saved but not sent.\n"
            "Run with --send to dispatch via SendGrid.[/dim]"
        )


if __name__ == "__main__":
    main()
