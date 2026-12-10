"""Shared JSON transport for model providers."""
from typing import Any

import requests

from ...domain.exceptions.llm_gateway_error import LLMGatewayError


def post_json(
    provider: str,
    url: str,
    payload: dict[str, object],
    headers: dict[str, str] | None = None,
) -> Any:
    """Send a bounded request and translate transport or JSON failures."""
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=(5, 60))
        response.raise_for_status()
    except requests.Timeout:
        raise LLMGatewayError(f"{provider} request timed out") from None
    except requests.HTTPError as error:
        status = error.response.status_code if error.response is not None else "unknown"
        raise LLMGatewayError(f"{provider} returned HTTP {status}") from None
    except requests.RequestException:
        raise LLMGatewayError(f"{provider} request failed") from None

    try:
        return response.json()
    except ValueError:
        raise LLMGatewayError(f"{provider} returned invalid JSON") from None
