"""Terminal input and output for human draft review."""
from collections.abc import Iterable

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from ...application.review_service import ReviewService
from ...domain.exceptions.invalid_review_error import InvalidReviewError
from ...domain.models.triaged_email import TriagedEmail
from .terminal import literal


def review_drafts(results: Iterable[TriagedEmail], review: ReviewService, console: Console) -> bool:
    """Present drafts and return whether a review was recorded."""
    changed = False
    actions = {"a": "approved", "e": "edited", "s": "skipped"}
    pending = [(result, draft) for result in results if (draft := result.drafting.draft) is not None]
    for position, (result, draft) in enumerate(pending, start=1):
        content = Text()
        content.append_text(literal(result.email.subject))
        content.append(f"\nPriority: {result.classification.priority.value}\nGrounding:\n")
        for index, chunk in enumerate(draft.knowledge_chunks, start=1):
            first_line = chunk.lstrip().splitlines()[0]
            heading = (
                first_line.lstrip("# ").strip() if first_line.startswith("#")
                else f"Knowledge-base excerpt {index}"
            )
            content.append_text(literal(f"  • {heading}\n"))
        content.append("\nDraft reply\n", style="bold")
        content.append_text(literal(draft.text))
        console.print(Panel(content, title=f"Draft {position} of {len(pending)}", border_style="cyan"))
        console.print("a  Approve   e  Edit   s  Skip   Enter  Leave unread   b  Back to menu")
        while True:
            try:
                choice = input("Review decision: ").strip().lower()
                if choice == "b":
                    return changed
                if not choice:
                    console.print("Left unread.")
                    break
                if choice not in actions:
                    console.print("Choose a, e, s, Enter, or b to go back.")
                    continue
                text = input("Replacement reply: ") if choice == "e" else None
                review.review(draft.email_id, actions[choice], text)
                console.print(f"{actions[choice].capitalize()} locally.")
                changed = True
                break
            except InvalidReviewError as error:
                console.print(literal(str(error)))
    return changed
