"""Domain error for inbox reviews."""


class EmailNotFoundError(LookupError):
    """The requested message does not exist in the inbox."""
