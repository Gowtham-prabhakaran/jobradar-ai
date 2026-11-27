from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
import respx
from tenacity import wait_none

from jobradar.sources import http as jr_http
from jobradar.sources.models import Company
from jobradar.sources.registry import AdzunaConfig, AdzunaSearch, fetch_all

Load = Callable[[str], Any]


@pytest.fixture(autouse=True)
def no_backoff() -> Iterator[None]:
    original = jr_http.get_json.retry.wait  # type: ignore[attr-defined]
    jr_http.get_json.retry.wait = wait_none()  # type: ignore[attr-defined]
    yield
    jr_http.get_json.retry.wait = original  # type: ignore[attr-defined]


@respx.mock
def test_fetch_all_collects_every_source_and_skips_failing_boards(
    load_fixture: Load, caplog: pytest.LogCaptureFixture
) -> None:
    respx.get("https://boards-api.greenhouse.io/v1/boards/groww/jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("greenhouse.json"))
    )
    respx.get("https://api.lever.co/v0/postings/fampay").mock(
        return_value=httpx.Response(200, json=load_fixture("lever.json"))
    )
    respx.get("https://api.ashbyhq.com/posting-api/job-board/atlan").mock(
        return_value=httpx.Response(200, json=load_fixture("ashby.json"))
    )
    respx.get("https://api.lever.co/v0/postings/gone").mock(return_value=httpx.Response(404))
    adzuna_route = respx.get(url__startswith="https://api.adzuna.com/v1/api/jobs/in/search/1").mock(
        return_value=httpx.Response(200, json=load_fixture("adzuna.json"))
    )

    companies = [
        Company(name="Groww", source="greenhouse", board_token="groww"),
        Company(name="FamPay", source="lever", board_token="fampay"),
        Company(name="Atlan", source="ashby", board_token="atlan"),
        Company(name="Gone", source="lever", board_token="gone"),
    ]
    adzuna = AdzunaConfig(
        app_id="id",
        app_key="key",
        country="in",
        searches=[AdzunaSearch(what="AI engineer", where="Chennai")],
    )

    with caplog.at_level(logging.WARNING):
        jobs = fetch_all(companies, adzuna)

    assert len(jobs) == 2 + 2 + 2 + 2
    assert {j.source for j in jobs} == {"greenhouse", "lever", "ashby", "adzuna"}
    assert adzuna_route.call_count == 1
    assert any("Gone" in r.getMessage() for r in caplog.records)


@respx.mock
def test_fetch_all_skips_adzuna_without_credentials(load_fixture: Load) -> None:
    respx.get("https://boards-api.greenhouse.io/v1/boards/groww/jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("greenhouse.json"))
    )
    jobs = fetch_all([Company(name="Groww", source="greenhouse", board_token="groww")], None)
    assert len(jobs) == 2
