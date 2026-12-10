"""Select the configured inbox provider."""
from collections.abc import Mapping

from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ...domain.ports.inbox_repository import InboxRepository
from .gmail_limits import GmailLimits
from .json_inbox_repository import JsonInboxRepository
from .settings import inbox_settings
from .report_settings import report_cutoff


def inbox_provider_name(settings: Mapping[str, str | None]) -> str:
    """Resolve the inbox provider name with the local default."""
    return (settings.get("INBOX_PROVIDER") or "json").strip().lower()


def create_inbox_repository() -> InboxRepository:
    """Build the local fixture adapter or the authorized Gmail adapter."""
    settings = inbox_settings()
    name = inbox_provider_name(settings)
    if name == "json":
        return JsonInboxRepository()
    if name != "gmail":
        raise InboxProviderError("INBOX_PROVIDER must be json or gmail")

    from .gmail_auth import create_gmail_client
    from .gmail_inbox_repository import GmailInboxRepository

    limits = GmailLimits.from_settings(settings)
    cutoff = report_cutoff(settings)
    return GmailInboxRepository(create_gmail_client(settings.get("GMAIL_TOKEN_FILE")), limits, cutoff)
