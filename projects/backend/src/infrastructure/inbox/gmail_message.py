"""Map Gmail message payloads into domain emails."""
from base64 import urlsafe_b64decode
from datetime import datetime, timezone
from html.parser import HTMLParser
from uuid import uuid4

from ...domain.models.email import Email
from ...domain.models.external_email_identity import ExternalEmailIdentity


class _HTMLText(HTMLParser):
    """Extract visible text without rendering HTML or loading external content."""

    def __init__(self) -> None:
        super().__init__()
        self.fragments: list[str] = []
        self._hidden: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "head") and self._hidden is None:
            self._hidden = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self._hidden:
            self._hidden = None

    def handle_data(self, data: str) -> None:
        if self._hidden is None and data.strip():
            self.fragments.append(data.strip())


def _body_parts(part: dict, mime_type: str) -> list[str]:
    disposition = next(
        (header["value"] for header in part.get("headers", [])
         if header["name"].casefold() == "content-disposition"),
        "",
    )
    if part.get("filename") or disposition.casefold().startswith("attachment"):
        return []
    children = part.get("parts", [])
    if children:
        return [text for child in children for text in _body_parts(child, mime_type)]
    data = part.get("body", {}).get("data")
    if part.get("mimeType") != mime_type or not data:
        return []
    return [urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", errors="replace")]


def parse_gmail_message(message: dict, mailbox: str) -> Email:
    """Decode a message's inline plain text or extract text from inline HTML."""
    payload = message["payload"]
    headers = {header["name"].casefold(): header["value"] for header in payload.get("headers", [])}
    body = "\n\n".join(_body_parts(payload, "text/plain"))
    if not body.strip():
        parser = _HTMLText()
        parser.feed("\n".join(_body_parts(payload, "text/html")))
        parser.close()
        body = "\n".join(parser.fragments)
    return Email(
        id=uuid4(),
        sender=headers.get("from") or "(Unknown sender)",
        subject=headers.get("subject") or "(No subject)",
        body=body,
        received_at=datetime.fromtimestamp(int(message["internalDate"]) / 1000, tz=timezone.utc),
        external_identity=ExternalEmailIdentity("gmail", mailbox, message["id"]),
    )
