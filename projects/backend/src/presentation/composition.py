"""Wire concrete adapters into the application services."""
from ..application.digest_service import DigestService
from ..application.review_service import ReviewService
from ..application.triage_service import TriageService
from ..domain.ports.digest_repository import DigestRepository
from ..domain.ports.digest_writer import DigestWriter
from ..domain.ports.inbox_repository import InboxRepository
from ..infrastructure.inbox.gmail_limits import GmailLimits
from ..infrastructure.inbox.provider import create_inbox_repository, inbox_provider_name
from ..infrastructure.inbox.report_settings import report_cutoff
from ..infrastructure.inbox.settings import inbox_settings
from ..infrastructure.llm import get_provider, llm_provider_name
from ..infrastructure.rag.tfidf_retriever import TfidfRetriever
from ..infrastructure.reporting.json_digest_repository import JsonDigestRepository
from ..infrastructure.reporting.markdown_digest_writer import MarkdownDigestWriter

from .cli.session_info import SessionInfo


def create_services(
    provider: str | None = None, model: str | None = None
) -> tuple[InboxRepository, TriageService, ReviewService, DigestService]:
    """Build one set of services sharing the same inbox and model gateway."""
    inbox = create_inbox_repository()
    gateway = get_provider(provider, model)
    return (
        inbox, TriageService(gateway, TfidfRetriever()), ReviewService(inbox),
        DigestService(inbox, gateway),
    )



def create_digest_outputs() -> tuple[DigestRepository, DigestWriter]:
    """Wire snapshot storage and the Markdown writer for the CLI."""
    return create_digest_repository(), MarkdownDigestWriter()


def create_digest_repository() -> DigestRepository:
    """Build the local digest history adapter for explicit save actions."""
    return JsonDigestRepository()


def configure_gmail() -> None:
    """Run the Gmail authorization adapter only on explicit request."""
    from ..infrastructure.inbox.gmail_auth import authorize_gmail

    authorize_gmail()


def describe_cli_session(provider: str | None = None) -> SessionInfo:
    """Return effective providers and public Gmail settings for the terminal."""
    settings = inbox_settings()
    inbox = inbox_provider_name(settings)
    llm = llm_provider_name(provider, settings)
    if inbox == "gmail":
        limits = GmailLimits.from_settings(settings)
        cutoff = report_cutoff(settings)
        return SessionInfo(inbox, llm, limits.max_messages, cutoff.zone.key, cutoff.at.isoformat(timespec="minutes"))
    return SessionInfo(inbox, llm)
