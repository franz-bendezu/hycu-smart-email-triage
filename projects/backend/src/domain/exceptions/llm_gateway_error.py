"""Raised when an LLM provider cannot fulfill a request."""


class LLMGatewayError(RuntimeError):
    """The provider is misconfigured, unavailable, or returned an invalid response."""
