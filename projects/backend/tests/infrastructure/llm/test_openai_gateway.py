"""Test the OpenAI request and response contract."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.email import Email
from src.infrastructure.llm.openai_gateway import OpenAIGateway
from src.infrastructure.llm.prompts import build_classification_prompt


def test_classifies_with_chat_completions() -> None:
    # Given
    email = Email("one", "a@example.com", "Update", "Success", datetime.now(timezone.utc))
    gateway = OpenAIGateway("test-token", "gpt-4o-mini")
    response = {"choices": [{"message": {"content": '{"priority":"FYI","sentiment":"Positive"}'}}]}

    # When
    with patch("src.infrastructure.llm.openai_gateway.post_json", return_value=response) as post:
        result = gateway.classify(email)

    # Then
    post.assert_called_once_with(
        "OpenAI", "https://api.openai.com/v1/chat/completions",
        {"model": "gpt-4o-mini", "messages": [{"role": "user", "content": build_classification_prompt(email)}]},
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
