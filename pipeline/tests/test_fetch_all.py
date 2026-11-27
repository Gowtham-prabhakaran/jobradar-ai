from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
import respx
from tenacity import wait_none

from jobradar.sources import http as jr_http
from jobradar.sources import workday
from jobradar.sources.models import Company
from jobradar.sources.registry import SourceSettings, fetch_all

Load = Callable[[str], Any]

SETTINGS = SourceSettings(
    search_queries=["AI engineer"],
    locations=["Chennai"],
    exclude_title_keywords=["director"],
    watchlist=["Infosys", "HCLTech", "HCL Technologies"],
)


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No retry backoff and no Workday pacing in tests."""
    retrying: list[Any] = [jr_http.get_json, jr_http.post_json]
    saved = [f.retry.wait for f in retrying]
    for f in retrying:
        f.retry.wait = wait_none()
    monkeypatch.setattr(workday, "REQUEST_DELAY_SEC", 0.0)
    yield
    for f, wait in zip(retrying, saved, strict=True):
        f.retry.wait = wait


def _mock_aggregators(load_fixture: Load) -> None:
    respx.get("https://remotive.com/api/remote-jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("remotive.json"))
    )
    respx.get("https://remoteok.com/api").mock(
        return_value=httpx.Response(200, json=load_fixture("remoteok.json"))
    )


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
    wd = "https://accenture.wd103.myworkdayjobs.com/wday/cxs/accenture/AccentureCareers"
    respx.post(f"{wd}/jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_list.json"))
    )
    respx.get(url__startswith=f"{wd}/job/").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_detail.json"))
    )
    respx.get(url__startswith="https://api.adzuna.com/v1/api/jobs/in/search/1").mock(
        return_value=httpx.Response(200, json=load_fixture("adzuna.json"))
    )
    respx.post("https://jooble.org/api/JKEY").mock(
        return_value=httpx.Response(200, json=load_fixture("jooble.json"))
    )
    _mock_aggregators(load_fixture)

    companies = [
        Company(name="Groww", source="greenhouse", board_token="groww"),
        Company(name="FamPay", source="lever", board_token="fampay"),
        Company(name="Atlan", source="ashby", board_token="atlan"),
        Company(name="Gone", source="lever", board_token="gone"),
        Company(name="Accenture", source="workday", board_token="accenture/wd103/AccentureCareers"),
        Company(name="Infosys", source="aggregator_only", board_token="infosys"),
    ]
    settings = SETTINGS.model_copy(
        update={"adzuna_app_id": "id", "adzuna_app_key": "AKEY", "jooble_api_key": "JKEY"}
    )

    with caplog.at_level(logging.INFO):
        jobs = fetch_all(companies, settings)

    sources = {j.source for j in jobs}
    assert sources == {
        "greenhouse", "lever", "ashby", "workday", "adzuna", "jooble", "remotive", "remoteok"
    }  # fmt: skip
    assert sum(j.source == "workday" for j in jobs) == 3
    assert any("Skipping Gone" in r.getMessage() for r in caplog.records)
    # Watchlist: Jooble's Infosys and HCL Technologies jobs, nothing else.
    watch = sorted(j.company_name for j in jobs if j.is_watchlist)
    assert watch == ["HCL Technologies Ltd", "Infosys Limited"]


@respx.mock
def test_fetch_all_without_optional_keys_skips_adzuna_and_jooble(
    load_fixture: Load, caplog: pytest.LogCaptureFixture
) -> None:
    respx.get("https://boards-api.greenhouse.io/v1/boards/groww/jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("greenhouse.json"))
    )
    _mock_aggregators(load_fixture)

    with caplog.at_level(logging.INFO):
        jobs = fetch_all(
            [Company(name="Groww", source="greenhouse", board_token="groww")], SETTINGS
        )

    assert {j.source for j in jobs} == {"greenhouse", "remotive", "remoteok"}
    assert "Adzuna disabled: no credentials" in caplog.text
    assert "Jooble disabled: no API key" in caplog.text


@respx.mock
def test_failed_keyed_requests_never_log_the_key(
    load_fixture: Load, caplog: pytest.LogCaptureFixture
) -> None:
    respx.get(url__startswith="https://api.adzuna.com/").mock(return_value=httpx.Response(500))
    respx.post(url__startswith="https://jooble.org/api/").mock(return_value=httpx.Response(403))
    _mock_aggregators(load_fixture)
    settings = SETTINGS.model_copy(
        update={
            "adzuna_app_id": "id",
            "adzuna_app_key": "ADZUNA-SECRET",
            "jooble_api_key": "JOOBLE-SECRET",
        }
    )

    with caplog.at_level(logging.DEBUG):
        fetch_all([], settings)

    assert "HTTP 500" in caplog.text and "HTTP 403" in caplog.text
    assert "SECRET" not in caplog.text
