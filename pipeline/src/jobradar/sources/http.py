"""Shared HTTP client with retry on rate limits and server errors."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

# httpx logs every request URL at INFO, and Adzuna/Jooble URLs carry API keys. Run logs are public
# (GitHub Actions on a public repo), so httpx's request log is silenced wherever fetchers are used.
logging.getLogger("httpx").setLevel(logging.WARNING)

RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
USER_AGENT = "jobradar-ai/0.1 (personal job matcher)"
# Workday career sites reject non-browser clients; requests are rate-limited (see workday.py).
BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in RETRYABLE_STATUS
    return isinstance(exc, httpx.TransportError)


def safe_error(exc: BaseException) -> str:
    """Describe an HTTP failure without the URL, which can carry API keys (Adzuna, Jooble)."""
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code}"
    return type(exc).__name__


def make_client() -> httpx.Client:
    return httpx.Client(
        timeout=20,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        follow_redirects=True,
    )


_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception(_is_retryable),
    reraise=True,
)


@_retry
def get_json(
    client: httpx.Client,
    url: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    """GET ``url`` and return its JSON body; retries 429/5xx/network errors up to 3 tries."""
    response = client.get(url, params=params, headers=headers)
    response.raise_for_status()
    return response.json()


@_retry
def post_json(
    client: httpx.Client,
    url: str,
    body: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> Any:
    """POST a JSON ``body`` and return the JSON response; same retry policy as ``get_json``."""
    response = client.post(url, json=body, headers=headers)
    response.raise_for_status()
    return response.json()
