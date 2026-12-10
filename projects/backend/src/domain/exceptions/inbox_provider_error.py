"""Configuration and service failures reported by inbox adapters."""


class InboxProviderError(RuntimeError):
    """An inbox provider could not complete the requested operation."""
