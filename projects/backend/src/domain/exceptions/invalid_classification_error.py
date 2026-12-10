"""Raised when a classification cannot be interpreted."""


class InvalidClassificationError(ValueError):
    """The response does not contain supported classification labels."""
