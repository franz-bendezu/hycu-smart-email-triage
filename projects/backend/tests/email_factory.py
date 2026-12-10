"""Build valid emails for tests that do not depend on the inbox fixture."""
from datetime import datetime
from uuid import uuid4

from src.domain.models.email import Email
from src.domain.models.external_email_identity import ExternalEmailIdentity


def make_email(sender: str, subject: str, body: str, received_at: datetime) -> Email:
    """Return an unread email with a distinct internal and source identity."""
    email_id = uuid4()
    return Email(
        email_id, sender, subject, body, received_at,
        ExternalEmailIdentity("test", "inbox", str(email_id)),
    )
