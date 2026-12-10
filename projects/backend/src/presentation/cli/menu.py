"""Interactive terminal workflow for one inbox session."""
from contextlib import nullcontext

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ...application.digest_service import DigestService
from ...application.digest_snapshot import save_digest_snapshot
from ...application.review_service import ReviewService
from ...application.triage_service import TriageService
from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.drafting_status import DraftingStatus
from ...domain.models.email_status import EmailStatus
from ...domain.models.morning_digest import MorningDigest
from ...domain.models.triaged_email import TriagedEmail
from ...domain.ports.digest_repository import DigestRepository
from ...domain.ports.digest_writer import DigestWriter
from ...domain.ports.inbox_repository import InboxRepository
from .review_prompt import review_drafts
from .session_info import SessionInfo
from .terminal import literal

_DRAFT_STATUS = {
    DraftingStatus.DRAFTED: "Ready for review",
    DraftingStatus.NOT_REQUIRED: "No draft needed",
    DraftingStatus.NO_CONTEXT: "No matching context",
}


def run_menu(
    inbox: InboxRepository, triage: TriageService, review: ReviewService, digest: DigestService,
    repository: DigestRepository, writer: DigestWriter, *, session: SessionInfo,
) -> None:
    """Run actions against shared inbox and triage state until the user exits."""
    console = Console()
    errors = Console(stderr=True)
    preview: MorningDigest | None = None
    _show_start(console, session)
    while True:
        try:
            choice = input("Choose an action: ").strip()
            if choice == "0":
                return
            if choice == "?":
                _show_actions(console)
            elif choice == "1":
                message = "Running triage…"
                if not console.is_terminal:
                    console.print(message)
                with console.status(message) if console.is_terminal else nullcontext():
                    results = triage.triage_unread(inbox)
                preview = None
                _show_triage(console, results)
            elif choice == "2":
                pending = [
                    result for email_id, result in triage.results().items()
                    if result.drafting.draft is not None
                    and inbox.get(email_id).status is EmailStatus.UNREAD
                ]
                if not pending:
                    console.print("No drafts awaiting review.")
                    console.print("Next: 1 to run triage or 3 to preview the digest.")
                else:
                    if review_drafts(pending, review, console):
                        preview = None
                    console.print("Next: 3 to preview the digest with your review decisions.")
            elif choice in ("3", "4", "5"):
                if preview is None:
                    message = "Generating digest…"
                    if not console.is_terminal:
                        console.print(message)
                    with console.status(message) if console.is_terminal else nullcontext():
                        preview = digest.generate_digest(triage.results())
                if choice == "3":
                    _show_digest(console, preview)
                    console.print("Next: 4 to save JSON or 5 to export Markdown.")
                elif choice == "4":
                    _, location = save_digest_snapshot(preview, repository)
                    console.print(literal(f"Digest snapshot written to {location}"), soft_wrap=True)
                else:
                    writer.write(preview)
                    console.print("Morning report written to outputs/morning_report.md")
            else:
                console.print("Choose a number from 0 to 5 or ? for the action list.")
        except EOFError:
            return
        except (OSError, LLMGatewayError, InvalidClassificationError, InboxProviderError) as error:
            errors.print(literal(f"Unable to complete the action: {error}"))
            console.print("Choose another action or press ? to view the menu.")


def _show_start(console: Console, session: SessionInfo) -> None:
    inbox = {"gmail": "Gmail", "json": "JSON sample inbox"}.get(session.inbox_provider, session.inbox_provider)
    llm = {"openai": "OpenAI", "mock": "Mock (offline)", "ollama": "Ollama"}.get(
        session.llm_provider, session.llm_provider,
    )
    lines = [f"Inbox: {inbox}", f"Model provider: {llm}"]
    if session.inbox_provider == "gmail":
        lines.append(f"Scope: Up to {session.gmail_max_messages} unread emails from the last {session.gmail_lookback_days} days.")
        lines.append("Triage applies Gmail priority labels to the selected emails.")
    if session.llm_provider == "openai":
        lines.append("Triage sends selected email text to OpenAI for classification and drafting.")
    console.print(Panel(literal("\n".join(lines)), title="Smart Email Triage", border_style="cyan"))
    _show_actions(console)
    console.print("Start with 1 to run triage. Press ? anytime to show the actions.")


def _show_actions(console: Console) -> None:
    actions = Table.grid(padding=(0, 2))
    actions.add_column(style="bold cyan")
    actions.add_column()
    actions.add_row("Inbox", "1  Run triage    2  Review drafts")
    actions.add_row("Report", "3  Preview digest    4  Save JSON    5  Export Markdown")
    actions.add_row("Session", "0  Exit    ?  Show actions")
    console.print(actions)


def _show_triage(console: Console, results: list[TriagedEmail]) -> None:
    if not results:
        console.print("No unread emails matched this run.")
        return
    table = Table(title="Triage results", title_justify="left")
    table.add_column("Email", ratio=3, overflow="fold")
    table.add_column("Priority")
    table.add_column("Sentiment")
    table.add_column("Draft")
    for result in results:
        table.add_row(
            literal(result.email.subject), result.classification.priority.value,
            result.classification.sentiment.value, _DRAFT_STATUS[result.drafting.status],
        )
    console.print(table)
    drafts = sum(result.drafting.draft is not None for result in results)
    console.print(f"Triaged {len(results)} unread emails. {drafts} ready for review.")
    console.print("Next: 2 to review drafts." if drafts else "Next: 3 to preview the digest.")


def _show_digest(console: Console, digest: MorningDigest) -> None:
    """Present the generated summary and recorded outcomes without writing files."""
    console.print(Panel(literal(digest.summary), title="Morning Digest", border_style="cyan"))
    console.print("Review counts: " + " · ".join(
        f"{status.value}: {count}" for status, count in digest.data.counts.items()
    ))
    if not digest.data.emails:
        console.print("No email outcomes to show.")
        return
    table = Table(title="Review outcomes", title_justify="left")
    table.add_column("Email", ratio=3, overflow="fold")
    table.add_column("Priority")
    table.add_column("Review")
    for email in digest.data.emails:
        subject = literal(email.subject)
        if email.edited_reply is not None:
            subject.append("\nEdited reply: ")
            subject.append_text(literal(email.edited_reply))
        table.add_row(subject, email.priority.value if email.priority else "Untriaged", email.status.value)
    console.print(table)
