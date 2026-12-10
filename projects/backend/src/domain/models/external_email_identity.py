"""Identity assigned to an email by its source."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ExternalEmailIdentity:
    """A provider message ID scoped to its source mailbox."""

    provider: str
    mailbox: str
    external_id: str

    def __post_init__(self) -> None:
        """Require every part of the identity to be nonblank text."""
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (self.provider, self.mailbox, self.external_id)
        ):
            raise ValueError("Provider, mailbox, and external email ID must be nonblank")
