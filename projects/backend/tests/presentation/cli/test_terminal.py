"""Keep model and email text literal in styled and plain terminals."""
from io import StringIO

from rich.console import Console

from src.presentation.cli.terminal import literal


def test_external_text_cannot_add_markup_or_terminal_controls() -> None:
    # Given
    buffer = StringIO()
    console = Console(file=buffer, force_terminal=False, width=80)
    external = (
        "\x1b[2J\x1b]0;untrusted title\x07[bold]literal[/bold]"
        "\x9b31m\u202e\x00\nNext line"
    )

    # When
    console.print(literal(external))

    # Then
    assert buffer.getvalue() == "[bold]literal[/bold]\nNext line\n"
