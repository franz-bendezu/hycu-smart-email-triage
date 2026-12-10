"""Command-line entry point for the email review workflow."""
import argparse
import sys
from collections.abc import Sequence

from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ..composition import create_digest_outputs, create_services
from .digest_export import export_digest
from .review_prompt import review_drafts


def main(argv: Sequence[str] | None = None) -> int:
    """Triage unread emails, optionally review drafts, and write the digest."""
    parser = argparse.ArgumentParser(description="Triage inbox email and generate a morning digest")
    parser.add_argument("--provider", choices=("mock", "ollama", "openai"))
    parser.add_argument("--model")
    parser.add_argument("--no-interactive", action="store_true")
    options = parser.parse_args(argv)

    try:
        inbox, triage, review, digest = create_services(options.provider, options.model)
        results = triage.triage_unread(inbox)
        if not options.no_interactive:
            review_drafts(results, review)
        report = digest.generate_digest(triage.results())
        repository, writer = create_digest_outputs()
        snapshot_path = export_digest(report, repository, writer)
    except (OSError, LLMGatewayError, InvalidClassificationError) as error:
        print(f"Unable to finish: {error}", file=sys.stderr)
        return 1

    print(f"Digest snapshot written to {snapshot_path}")
    print("Morning report written to outputs/morning_report.md")
    return 0
