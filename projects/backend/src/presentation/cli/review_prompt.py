"""Terminal input and output for human draft review."""
from collections.abc import Iterable

from ...application.review_service import ReviewService
from ...domain.exceptions.invalid_review_error import InvalidReviewError
from ...domain.models.triaged_email import TriagedEmail


def review_drafts(results: Iterable[TriagedEmail], review: ReviewService) -> None:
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
