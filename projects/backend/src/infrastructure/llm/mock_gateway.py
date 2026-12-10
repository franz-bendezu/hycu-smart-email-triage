"""Deterministic offline generation for email classification."""
import json
import re

from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.classification_result import ClassificationResult
from ...domain.models.email import Email
from .classification import parse_classification
from .prompts import CLASSIFICATION_TASK, EMAIL_END, EMAIL_START, build_classification_prompt


class MockGateway:
    """Classify messages using deterministic text rules."""

    def generate(self, prompt: str) -> str:
        """Return deterministic JSON for a classification prompt."""
        instructions, start, email = prompt.partition(f"\n{EMAIL_START}\n")
        if (
            instructions.split("\n", 1)[0] != CLASSIFICATION_TASK
            or not start
            or not email.endswith(f"\n{EMAIL_END}")
        ):
            raise LLMGatewayError("Mock provider currently supports classification prompts")

        words = set(re.findall(r"[a-z]+", email.removesuffix(f"\n{EMAIL_END}").lower()))
        if words & {"outage", "expires", "escalate", "failing"} or {"checkout", "error"} <= words:
            priority = "Urgent"
        elif words & {"newsletter", "roundup"}:
            priority = "Newsletter"
        elif words & {"could", "can", "please", "should"} and "?" in email:
            priority = "Action Required"
        else:
            priority = "FYI"

        if words & {"error", "errors", "failing", "expired", "outage"}:
            sentiment = "Negative"
        elif words & {"thanks", "successfully", "liked"}:
            sentiment = "Positive"
        else:
            sentiment = "Neutral"
        return json.dumps({"priority": priority, "sentiment": sentiment})

    def classify(self, email: Email) -> ClassificationResult:
        """Classify an email using the shared prompt and local rules."""
        return parse_classification(self.generate(build_classification_prompt(email)))
