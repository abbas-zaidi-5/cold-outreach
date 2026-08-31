"""
Interactive terminal review — shows each email draft and lets you
approve / edit / skip / quit before anything is sent.
"""
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from models import EmailDraft

console = Console()


def _info_table(draft: EmailDraft) -> Table:
    t = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
    t.add_column(style="bold cyan", width=14)
    t.add_column()
    t.add_row("To", f"{draft.contact.full_name}  <{draft.contact.email or 'no email'}>")
    t.add_row("Title", draft.contact.title or "—")
    t.add_row("Company", f"{draft.company.name}  ({draft.company.employee_count or '?'} employees)")
    t.add_row("Role bucket", draft.role_type)
    t.add_row("Industry", draft.company.industry or "—")
    location = ", ".join(
        filter(None, [draft.contact.city, draft.contact.state, draft.contact.country])
    )
    if location:
        t.add_row("Location", location)
    return t


def review_draft(draft: EmailDraft, index: int, total: int) -> str:
    """
    Display the draft and prompt the user.
    Returns: 'approved' | 'edited' | 'skipped' | 'quit'
    """
    console.print()
    console.rule(f"[bold white]Email {index} / {total}[/bold white]")

    console.print(Panel(_info_table(draft), title="Contact", border_style="blue", padding=(0, 1)))

    hook_text = Text(draft.research.hook, style="italic dim")
    console.print(Panel(hook_text, title="Research hook", border_style="dim", padding=(0, 1)))

    email_text = Text()
    email_text.append("Subject: ", style="bold green")
    email_text.append(draft.subject + "\n\n", style="green")
    email_text.append(draft.body)
    console.print(Panel(email_text, title="Draft", border_style="green", padding=(1, 2)))

    while True:
        choice = Prompt.ask(
            "  [bold][A][/bold]pprove  [bold][E][/bold]dit  [bold][S][/bold]kip  [bold][Q][/bold]uit",
            choices=["a", "e", "s", "q", "A", "E", "S", "Q"],
            default="a",
            show_choices=False,
            show_default=False,
        ).lower()

        if choice == "a":
            console.print("  [green]✓ Approved[/green]")
            return "approved"

        elif choice == "e":
            status = _edit_inline(draft)
            # Re-display the updated draft before confirming
            updated = Text()
            updated.append("Subject: ", style="bold green")
            updated.append(draft.subject + "\n\n", style="green")
            updated.append(draft.body)
            console.print(Panel(updated, title="Updated draft", border_style="yellow", padding=(1, 2)))
            return status

        elif choice == "s":
            console.print("  [yellow]→ Skipped[/yellow]")
            return "skipped"

        elif choice == "q":
            confirm = Prompt.ask(
                "  Quit and stop reviewing remaining emails? [y/N]", default="n"
            ).lower()
            if confirm == "y":
                return "quit"


def _edit_inline(draft: EmailDraft) -> str:
    console.print("\n  [bold]Edit mode[/bold] — press Enter on a blank line to keep the current value\n")

    original_subject = draft.subject
    original_body = draft.body

    new_subject = input(f"  Subject [{draft.subject}]: ").strip()
    if new_subject:
        draft.subject = new_subject

    console.print(f"\n  Current body:\n\n{draft.body}\n")
    console.print(
        "  [dim]Paste new body, then type END on its own line."
        " Press Enter immediately to keep current body.[/dim]"
    )

    lines: list[str] = []
    while True:
        line = input()
        if line.strip().upper() == "END":
            break
        if line == "" and not lines:
            # User pressed Enter immediately — keep original body
            break
        lines.append(line)

    if lines:
        draft.body = "\n".join(lines)

    changed = draft.subject != original_subject or draft.body != original_body
    return "edited" if changed else "approved"
