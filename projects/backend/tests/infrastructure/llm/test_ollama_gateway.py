"""Test the Ollama request and response contract."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.exceptions.invalid_classification_error import InvalidClassificationError
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.email import Email
from src.infrastructure.llm.ollama_gateway import OllamaGateway
from src.infrastructure.llm.prompts import build_classification_prompt, build_email_prompt, build_summary_prompt


def test_classifies_with_nonstreaming_request() -> None:
    # Given
    email = Email("one", "a@example.com", "Invite", "Help", datetime.now(timezone.utc))
    gateway = OllamaGateway("http://localhost:11434/", "llama3.2")
    response = {"response": '{"priority":"Action Required","sentiment":"Neutral"}'}

    # When
    with patch("src.infrastructure.llm.ollama_gateway.post_json", return_value=response) as post:
        result = gateway.classify(email)

    # Then
    post.assert_called_once_with(
        "Ollama", "http://localhost:11434/api/generate",
        {"model": "llama3.2", "prompt": build_classification_prompt(email), "stream": False},
    )
    assert result == ClassificationResult("Action Required", "Neutral")


def test_rejects_invalid_labels() -> None:
    # Given
    email = Email("one", "a@example.com", "Invite", "Help", datetime.now(timezone.utc))
    gateway = OllamaGateway("http://localhost:11434", "llama3.2")
    response = {"response": '{"priority":"Other","sentiment":"Neutral"}'}

    # When / Then
    with patch("src.infrastructure.llm.ollama_gateway.post_json", return_value=response):
        with pytest.raises(InvalidClassificationError, match="priority"):
            gateway.classify(email)


@pytest.mark.parametrize("response", [{}, [], {"response": " "}])
def test_rejects_missing_text(response: object) -> None:
    # Given
    gateway = OllamaGateway("http://localhost:11434", "llama3.2")

    # When / Then
    with patch("src.infrastructure.llm.ollama_gateway.post_json", return_value=response):
        with pytest.raises(LLMGatewayError, match="missing generated text"):
            gateway.generate("prompt")


def test_rejects_invalid_base_url() -> None:
    # Given an invalid provider URL
    # When / Then
    with pytest.raises(LLMGatewayError, match="OLLAMA_BASE_URL"):
        OllamaGateway("file:///tmp/model", "llama3.2")



def test_draft_sends_shared_grounded_prompt() -> None:
    # Given
    email = Email("one", "a@example.com", "Invite", "Help", datetime.now(timezone.utc))
    gateway = OllamaGateway("http://localhost:11434", "llama3.2")
    chunks = ("## Invites\nInvites expire after 24 hours.",)
    response = {"response": "Grounded reply"}

    # When
    with patch("src.infrastructure.llm.ollama_gateway.post_json", return_value=response) as post:
        draft = gateway.draft(email, chunks)

    # Then
    payload = post.call_args.args[2]
    assert payload["prompt"] == build_email_prompt(email, chunks)
    assert draft == "Grounded reply"



def test_summarize_uses_shared_digest_prompt() -> None:
    # Given
    gateway = OllamaGateway("http://localhost:11434", "llama3.2")
    response = {"response": "Morning overview"}

    # When
    with patch("src.infrastructure.llm.ollama_gateway.post_json", return_value=response) as post:
        summary = gateway.summarize(DigestData(()))

    # Then
    payload = post.call_args.args[2]
    assert payload["prompt"] == build_summary_prompt(DigestData(()))
    assert summary == "Morning overview"
