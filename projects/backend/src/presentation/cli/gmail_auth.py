"""Command for one-time Gmail OAuth consent."""
import sys

from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ..composition import configure_gmail


def main() -> int:
    """Start consent and report whether token setup succeeded."""
    try:
        configure_gmail()
    except InboxProviderError as error:
        print(f"Unable to authorize Gmail: {error}", file=sys.stderr)
        return 1
    print("Gmail OAuth token saved. Set INBOX_PROVIDER=gmail to use it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
