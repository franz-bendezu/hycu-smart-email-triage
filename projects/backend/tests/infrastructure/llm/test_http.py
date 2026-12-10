"""Test the shared model transport without a network."""
from unittest.mock import Mock, patch

import pytest
import requests

from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.infrastructure.llm.http import post_json


def test_sends_json_with_bounded_timeout() -> None:
    # Given
    response = Mock()
    response.json.return_value = {"response": "sample"}

    # When
    with patch("src.infrastructure.llm.http.requests.post", return_value=response) as post:
        result = post_json("Example", "https://example.test", {"prompt": "hello"})

    # Then
    post.assert_called_once_with(
        "https://example.test", json={"prompt": "hello"}, headers=None, timeout=(5, 60),
    )
    response.raise_for_status.assert_called_once_with()
    assert result == {"response": "sample"}


@pytest.mark.parametrize(
    ("error", "message"),
    [(requests.Timeout(), "timed out"), (requests.ConnectionError(), "request failed")],
)
def test_transport_errors_are_clear(error: Exception, message: str) -> None:
    # Given a transport failure
    # When / Then
    with patch("src.infrastructure.llm.http.requests.post", side_effect=error):
        with pytest.raises(LLMGatewayError, match=message):
            post_json("Example", "https://example.test", {})


def test_http_failure_reports_status() -> None:
    # Given
    response = requests.Response()
    response.status_code = 429

    # When / Then
    with patch("src.infrastructure.llm.http.requests.post", return_value=response):
        with pytest.raises(LLMGatewayError, match="HTTP 429"):
            post_json("Example", "https://example.test", {})


def test_invalid_response_json_reports_gateway_error() -> None:
    # Given
    response = Mock()
    response.json.side_effect = ValueError("invalid")

    # When / Then
    with patch("src.infrastructure.llm.http.requests.post", return_value=response):
        with pytest.raises(LLMGatewayError, match="invalid JSON"):
            post_json("Example", "https://example.test", {})
