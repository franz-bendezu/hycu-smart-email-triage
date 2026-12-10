"""Interactive terminal workflow for one inbox session."""
import sys

from ...application.digest_service import DigestService
from ...application.digest_snapshot import save_digest_snapshot
from ...application.review_service import ReviewService
from ...application.triage_service import TriageService
from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.email_status import EmailStatus
from ...domain.models.morning_digest import MorningDigest
from ...domain.ports.digest_repository import DigestRepository
from ...domain.ports.digest_writer import DigestWriter
from ...domain.ports.inbox_repository import InboxRepository
from .review_prompt import review_drafts

_MENU = """\n1. Run triage
2. Review drafts
3. Preview digest
4. Save JSON snapshot
5. Export Markdown report
0. Exit"""


def run_menu(
    inbox: InboxRepository, triage: TriageService, review: ReviewService, digest: DigestService,
    repository: DigestRepository, writer: DigestWriter,
) -> None:
    """Run actions against shared inbox and triage state until the user exits."""
    preview: MorningDigest | None = None
    while True:
        try:
            print(_MENU)
            choice = input("Choose an action: ").strip()
            if choice == "0":
                return
            if choice == "1":
                results = triage.triage_unread(inbox)
                preview = None
                print(f"Triaged {len(results)} unread emails.")
                for result in results:
                    print(
                        f"- {result.email.subject} | {result.classification.priority.value} "
                        f"| {result.classification.sentiment.value} | {result.drafting.status.value}"
                    )
            elif choice == "2":
                pending = [
                    result for email_id, result in triage.results().items()
                    if result.drafting.draft is not None
                    and inbox.get(email_id).status is EmailStatus.UNREAD
                ]
                if not pending:
                    print("No drafts awaiting review. Run triage to find eligible emails.")
                elif review_drafts(pending, review):
                    preview = None
            elif choice in ("3", "4", "5"):
                if preview is None:
                    preview = digest.generate_digest(triage.results())
                if choice == "3":
                    _show_digest(preview)
                elif choice == "4":
                    _, location = save_digest_snapshot(preview, repository)
                    print(f"Digest snapshot written to {location}")
                else:
                    writer.write(preview)
                    print("Morning report written to outputs/morning_report.md")
            else:
                print("Choose a number from 0 to 5.")
        except EOFError:
            return
        except (OSError, LLMGatewayError, InvalidClassificationError, InboxProviderError) as error:
            print(f"Unable to complete the action: {error}", file=sys.stderr)


def _show_digest(digest: MorningDigest) -> None:
    """Present the generated summary and recorded outcomes without writing files."""
    print(f"\nMorning Digest\n\n{digest.summary}")
    print("\nReview counts: " + ", ".join(
        f"{status.value}: {count}" for status, count in digest.data.counts.items()
    ))
    for email in digest.data.emails:
        priority = email.priority.value if email.priority else "Untriaged"
        print(f"- {email.subject} | {priority} | {email.status.value}")
        if email.edited_reply is not None:
            print(f"  Edited reply: {email.edited_reply}")
