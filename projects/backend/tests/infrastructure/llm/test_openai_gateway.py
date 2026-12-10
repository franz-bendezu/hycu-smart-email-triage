"""Test the OpenAI request and response contract."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.domain.models.classification_result import ClassificationResult
from src.infrastructure.llm.openai_gateway import OpenAIGateway
from src.infrastructure.llm.prompts import build_classification_prompt, build_email_prompt, build_summary_prompt
from tests.email_factory import make_email


def test_classifies_with_chat_completions() -> None:
    # Given
    email = make_email("a@example.com", "Update", "Success", datetime.now(timezone.utc))
    gateway = OpenAIGateway("test-token", "gpt-4o-mini")
    response = {"choices": [{"message": {"content": '{"priority":"FYI","sentiment":"Positive"}'}}]}

    # When
    with patch("src.infrastructure.llm.openai_gateway.post_json", return_value=response) as post:
        result = gateway.classify(email)

    # Then
    post.assert_called_once_with(
        "OpenAI", "https://api.openai.com/v1/chat/completions",
        {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": build_classification_prompt(email)}],
            "response_format": {"type": "json_object"},
        },
        {"Authorization": "Bearer test-token"},
    )
    assert result == ClassificationResult("FYI", "Positive")


@pytest.mark.parametrize("response", [None, {"choices": []}, {"choices": [{"message": {"content": None}}]}])
def test_rejects_missing_text(response: object) -> None:
    # Given
    gateway = OpenAIGateway("test-token", "gpt-4o-mini")

    # When / Then
    with patch("src.infrastructure.llm.openai_gateway.post_json", return_value=response):
        with pytest.raises(LLMGatewayError, match="missing generated text"):
            gateway.generate("prompt")



def test_draft_sends_shared_grounded_prompt() -> None:
    # Given
    email = make_email("a@example.com", "Invite", "Help", datetime.now(timezone.utc))
    gateway = OpenAIGateway("test-token", "gpt-4o-mini")
    chunks = ("## Invites\nInvites expire after 24 hours.",)
    response = {"choices": [{"message": {"content": "Grounded reply"}}]}

    # When
    with patch("src.infrastructure.llm.openai_gateway.post_json", return_value=response) as post:
        draft = gateway.draft(email, chunks)

    # Then
    payload = post.call_args.args[2]
    assert payload["messages"][0]["content"] == build_email_prompt(email, chunks)
    assert "response_format" not in payload
    assert draft == "Grounded reply"



def test_summarize_uses_shared_digest_prompt() -> None:
    # Given
    gateway = OpenAIGateway("test-token", "gpt-4o-mini")
    response = {"choices": [{"message": {"content": "Morning overview"}}]}

    # When
    with patch("src.infrastructure.llm.openai_gateway.post_json", return_value=response) as post:
        summary = gateway.summarize(DigestData(()))

    # Then
    payload = post.call_args.args[2]
    assert payload["messages"][0]["content"] == build_summary_prompt(DigestData(()))
    assert "response_format" not in payload
    assert summary == "Morning overview"
