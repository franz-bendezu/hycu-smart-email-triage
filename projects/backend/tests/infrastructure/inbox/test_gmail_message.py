"""Decode Gmail messages without rendering content or loading attachments."""
from base64 import urlsafe_b64encode
from datetime import datetime, timezone

from src.domain.models.external_email_identity import ExternalEmailIdentity
from src.infrastructure.inbox.gmail_message import parse_gmail_message


def _part(mime_type: str, text: str, **attributes: object) -> dict:
    return {
        "mimeType": mime_type,
        "body": {"data": urlsafe_b64encode(text.encode()).decode().rstrip("=")},
        **attributes,
    }


def test_prefers_nested_inline_plain_text_and_ignores_attachments() -> None:
    # Given
    message = {
        "id": "gmail-message", "internalDate": "1000",
        "payload": {
            "headers": [{"name": "From", "value": "a@example.com"}, {"name": "Subject", "value": "Résumé"}],
            "parts": [
                _part("text/plain", "Detached text", filename="notes.txt"),
                {"mimeType": "multipart/alternative", "parts": [
                    _part("text/html", "<p>HTML alternative</p>"),
                    _part("text/plain", "  Plain résumé\n"),
                ]},
            ],
        },
    }

    # When
    email = parse_gmail_message(message, "me@example.com")

    # Then
    assert email.sender == "a@example.com"
    assert email.subject == "Résumé"
    assert email.body == "  Plain résumé\n"
    assert email.received_at == datetime.fromtimestamp(1, timezone.utc)
    assert email.external_identity == ExternalEmailIdentity("gmail", "me@example.com", "gmail-message")


def test_html_only_message_falls_back_to_visible_text() -> None:
    # Given
    message = {
        "id": "gmail-message", "internalDate": "1000",
        "payload": _part(
            "text/html",
            "<head><title>Hidden</title></head><p>Hello &amp; welcome</p><script>alert(1)</script>",
        ),
    }

    # When
    email = parse_gmail_message(message, "me@example.com")

    # Then
    assert email.body == "Hello & welcome"
