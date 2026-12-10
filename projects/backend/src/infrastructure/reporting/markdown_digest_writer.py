"""Write morning reports to a local Markdown file."""
from html import escape
from pathlib import Path
from tempfile import NamedTemporaryFile

from ...domain.models.morning_digest import MorningDigest

_REPORT_PATH = Path(__file__).resolve().parents[3] / "outputs" / "morning_report.md"


class MarkdownDigestWriter:
    """Replace the report atomically after writing the complete content."""

    def __init__(self, path: Path = _REPORT_PATH) -> None:
        self._path = path

    def write(self, digest: MorningDigest) -> None:
        """Render and publish Markdown using a temporary file on the same filesystem."""
        markdown = _render(digest)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        file = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self._path.parent, delete=False
        )
        temporary_path = Path(file.name)
        try:
            with file:
                file.write(markdown)
            temporary_path.replace(self._path)
        finally:
            temporary_path.unlink(missing_ok=True)


def _render(digest: MorningDigest) -> str:
    coverage = digest.data.coverage
    lines = ["# Morning Report", ""]
    if coverage.window:
        lines.append(f"**Reporting window:** {coverage.window.local_range()}")
    elif coverage.source == "sample":
        lines.append("**Source:** Sample inbox")
    lines.append(f"**Processed:** {len(digest.data.emails)} emails")
    if coverage.partial:
        lines.append("**Coverage:** Partial — the message cap left eligible unread emails unprocessed.")
    lines.extend(["", "## Summary", "", digest.summary, "", "## Inbox outcomes", ""])
    if digest.data.emails:
        lines.extend([
            "| Email | Priority | Sentiment | Drafting | Review | Edited reply |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for email in digest.data.emails:
            priority = email.priority.value if email.priority else "Untriaged"
            sentiment = email.sentiment.value if email.sentiment else "—"
            drafting = email.drafting_status.value if email.drafting_status else "—"
            lines.append(
                f"| {_cell(email.subject)} | {priority} | {sentiment} | {drafting} "
                f"| {email.status.value} | {_cell(email.edited_reply or '—')} |"
            )
    else:
        lines.append("There are no email outcomes to report.")
    replies = [email for email in digest.data.emails if email.review_reply is not None]
    if replies:
        lines.extend(["", "## Draft responses", ""])
        for email in replies:
            label = "Edited reply" if email.edited_reply is not None else "Generated draft"
            lines.extend([
                f"### {_cell(email.subject)}",
                "",
                f"{label} · Review: {email.status.value}",
                "",
                *(f"> {escape(line)}".rstrip() for line in (email.review_reply or "").splitlines()),
                "",
            ])
    return "\n".join(lines).rstrip() + "\n"


def _cell(text: str) -> str:
    """Keep untrusted text within one Markdown table cell."""
    return escape(text).replace("|", "&#124;").replace("\\", "&#92;").replace(
        "\r\n", "\n"
    ).replace("\r", "\n").replace("\n", "<br>")
