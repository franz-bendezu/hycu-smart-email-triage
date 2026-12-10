"""Command-line entry point for the email review workflow."""
import argparse
import sys
from collections.abc import Iterable, Sequence

from ...application.review_service import ReviewService
from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.exceptions.invalid_review_error import InvalidReviewError
from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.triaged_email import TriagedEmail
from ..composition import create_digest_writer, create_services


def main(argv: Sequence[str] | None = None) -> int:
    """Triage unread emails, optionally review drafts, and write the digest."""
    parser = argparse.ArgumentParser(description="Triage inbox email and generate a morning digest")
    parser.add_argument("--provider", choices=("mock", "ollama", "openai"))
    parser.add_argument("--model")
    parser.add_argument("--no-interactive", action="store_true")
    options = parser.parse_args(argv)

    try:
        inbox, triage, review, digest = create_services(options.provider, options.model)
        results = triage.triage_unread(inbox)
        if not options.no_interactive:
            _review_drafts(results, review)
        report = digest.generate_digest(triage.results())
        create_digest_writer().write(report)
    except (OSError, LLMGatewayError, InvalidClassificationError) as error:
        print(f"Unable to finish: {error}", file=sys.stderr)
        return 1

    print("Morning report written to outputs/morning_report.md")
    return 0


def _review_drafts(results: Iterable[TriagedEmail], review: ReviewService) -> None:
    """Present drafts and record explicit review decisions."""
    actions = {"a": "approved", "e": "edited", "s": "skipped"}
    for result in results:
        draft = result.drafting.draft
        if draft is None:
            continue
        print(f"\n{result.email.subject}\n\n{draft.text}")
        while True:
            try:
                choice = input("[a] Approve, [e] Edit, [s] Skip, [Enter] Leave unread: ").strip().lower()
                if not choice:
                    break
                if choice not in actions:
                    print("Choose a, e, s, or Enter.")
                    continue
                text = input("Replacement reply: ") if choice == "e" else None
                review.review(draft.email_id, actions[choice], text)
                break
            except InvalidReviewError as error:
                print(error)
            except EOFError:
                return
