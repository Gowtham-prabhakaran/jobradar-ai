"""Shared HTTP client with retry on rate limits and server errors."""

from __future__ import annotations

from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
USER_AGENT = "jobradar-ai/0.1 (personal job matcher)"


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in RETRYABLE_STATUS
    return isinstance(exc, httpx.TransportError)


def make_client() -> httpx.Client:
    return httpx.Client(
        timeout=20,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        follow_redirects=True,
    )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_is_retryable),
    reraise=True,
)
def get_json(client: httpx.Client, url: str, params: dict[str, Any] | None = None) -> Any:
    """GET ``url`` and return its JSON body; retries 429/5xx/network errors up to 3 tries."""
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()
