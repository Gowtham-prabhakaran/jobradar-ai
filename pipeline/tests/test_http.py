from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest
import respx
from tenacity import wait_none

from jobradar.sources import http as jr_http

URL = "https://api.example.test/jobs"


@pytest.fixture(autouse=True)
def no_backoff() -> Iterator[None]:
    original = jr_http.get_json.retry.wait  # type: ignore[attr-defined]
    jr_http.get_json.retry.wait = wait_none()  # type: ignore[attr-defined]
    yield
    jr_http.get_json.retry.wait = original  # type: ignore[attr-defined]


@respx.mock
def test_get_json_retries_429_then_succeeds() -> None:
    route = respx.get(URL).mock(
        side_effect=[httpx.Response(429), httpx.Response(503), httpx.Response(200, json={"ok": 1})]
    )
    with jr_http.make_client() as client:
        assert jr_http.get_json(client, URL) == {"ok": 1}
    assert route.call_count == 3


@respx.mock
def test_get_json_gives_up_after_three_attempts() -> None:
    route = respx.get(URL).mock(return_value=httpx.Response(500))
    with jr_http.make_client() as client, pytest.raises(httpx.HTTPStatusError):
        jr_http.get_json(client, URL)
    assert route.call_count == 3


@respx.mock
def test_get_json_does_not_retry_404() -> None:
    route = respx.get(URL).mock(return_value=httpx.Response(404))
    with jr_http.make_client() as client, pytest.raises(httpx.HTTPStatusError):
        jr_http.get_json(client, URL)
    assert route.call_count == 1


def test_client_has_20s_timeout() -> None:
    with jr_http.make_client() as client:
        assert client.timeout == httpx.Timeout(20)
