"""Deterministic offline generation for classification, drafting, and summaries."""
import json
import re
from collections.abc import Sequence

from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.classification_result import ClassificationResult
from ...domain.models.digest_data import DigestData
from ...domain.models.email import Email
from ...domain.models.priority import Priority
from ...domain.models.sentiment import Sentiment
from .classification import parse_classification
from .prompts import (
    CLASSIFICATION_TASK, EMAIL_END, EMAIL_START, SUMMARY_TASK,
    build_classification_prompt, build_email_prompt, build_summary_prompt,
)


class MockGateway:
    """Provide deterministic offline results for the email workflow."""

    def generate(self, prompt: str) -> str:
        """Generate deterministic output for a supported prompt."""
        instructions, start, email = prompt.partition(f"\n{EMAIL_START}\n")
        task = instructions.split("\n", 1)[0]
        if task not in (CLASSIFICATION_TASK, "#email", SUMMARY_TASK):
            raise LLMGatewayError("Mock provider supports classification, reply, and summary prompts")
        if not start or not email.endswith(f"\n{EMAIL_END}"):
            raise LLMGatewayError("Mock provider requires a delimited email prompt")
        if task == "#email":
            return _draft_from_prompt(instructions)

        data = email.removesuffix(f"\n{EMAIL_END}")
        if task == SUMMARY_TASK:
            return _summarize_digest(data)

        words = set(re.findall(r"[a-z]+", data.lower()))
        if words & {"outage", "expires", "escalate", "failing"} or {"checkout", "error"} <= words:
            priority = Priority.URGENT
        elif words & {"newsletter", "roundup"}:
            priority = Priority.NEWSLETTER
        elif words & {"could", "can", "please", "should"} and "?" in email:
            priority = Priority.ACTION_REQUIRED
        else:
            priority = Priority.FYI

        if words & {"error", "errors", "failing", "expired", "outage"}:
            sentiment = Sentiment.NEGATIVE
        elif words & {"thanks", "successfully", "liked"}:
            sentiment = Sentiment.POSITIVE
        else:
            sentiment = Sentiment.NEUTRAL
        return json.dumps({"priority": priority, "sentiment": sentiment})

    def classify(self, email: Email) -> ClassificationResult:
        """Classify an email using the shared prompt and local rules."""
        return parse_classification(self.generate(build_classification_prompt(email)))

    def draft(self, email: Email, knowledge_chunks: Sequence[str]) -> str:
        """Generate a reply using the shared grounded prompt."""
        return self.generate(build_email_prompt(email, knowledge_chunks))

    def summarize(self, digest_data: DigestData) -> str:
        """Summarize the inbox through the shared digest prompt."""
        return self.generate(build_summary_prompt(digest_data))


def _draft_from_prompt(instructions: str) -> str:
    """Build a reply from the excerpt bodies in the shared prompt."""
    _, marker, encoded_chunks = instructions.partition("\nKnowledge excerpts (JSON): ")
    try:
        chunks = json.loads(encoded_chunks) if marker else None
    except ValueError:
        raise LLMGatewayError("Mock drafting requires valid knowledge excerpts") from None
    if not isinstance(chunks, list) or not chunks or any(
        not isinstance(chunk, str) or not chunk.strip() for chunk in chunks
    ):
        raise LLMGatewayError("Mock drafting requires nonblank knowledge excerpts")

    paragraphs = []
    for chunk in chunks:
        heading, _, body = chunk.partition("\n")
        paragraphs.append(body.strip() if heading.startswith("#") and body.strip() else chunk.strip())
    excerpts = "\n\n".join(paragraphs)
    return f"Thanks for reaching out. Here is the relevant guidance:\n\n{excerpts}"


def _summarize_digest(data: str) -> str:
    """Summarize the recorded inbox counts without external services."""
    try:
        payload = json.loads(data)
        counts = payload["counts"]
        unread = counts["unread"]
        approved = counts["approved"]
        edited = counts["edited"]
        skipped = counts["skipped"]
        total = unread + approved + edited + skipped
    except (ValueError, KeyError, TypeError):
        raise LLMGatewayError("Mock summarization requires inbox counts") from None

    summary = (
        f"The inbox contains {total} messages. "
        f"**{unread} unread**, {approved} approved, {edited} edited, and {skipped} skipped."
    )
    points = [
        f"- {row['source_excerpt'].splitlines()[0]}"
        for row in payload.get("emails", []) if row.get("source_excerpt")
    ]
    if points:
        summary += "\n\n### Key points\n\n" + "\n".join(points)
    return summary
