from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import respx

from jobradar.sources import adzuna, jooble, remoteok, remotive, workday
from jobradar.sources.http import make_client
from jobradar.sources.models import Company, JobIn

Load = Callable[[str], Any]
NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)


# --- Remotive ----------------------------------------------------------------------------------


def test_remotive_parse(load_fixture: Load) -> None:
    jobs = remotive.parse(load_fixture("remotive.json"))

    assert len(jobs) == 2
    job = jobs[1]
    assert job.source == "remotive"
    assert job.external_id == "2091179"
    assert job.company_name == "Steward Web Development"
    assert job.title == "WordPress Theme & Plugin Developer"
    assert job.location == "Americas, LATAM, Canada, USA timezones"
    assert job.remote is True
    assert job.url.startswith("https://remotive.com/remote-jobs/")
    # Remotive timestamps have no offset; they are UTC.
    assert job.posted_at == datetime(2026, 11, 24, 10, 31, 32, tzinfo=UTC)
    assert job.description_text and "<p" not in job.description_text
    # Trailing whitespace in company names is trimmed.
    assert jobs[0].company_name == "Creative Force"


@respx.mock
def test_remotive_fetch_uses_categories_not_per_query_searches(load_fixture: Load) -> None:
    route = respx.get("https://remotive.com/api/remote-jobs").mock(
        return_value=httpx.Response(200, json=load_fixture("remotive.json"))
    )
    with make_client() as client:
        jobs = remotive.fetch(client)
    # One request per category (Remotive asks for at most ~4 requests a day).
    assert route.call_count == len(remotive.CATEGORIES) <= 4
    assert {c.request.url.params["category"] for c in route.calls} == set(remotive.CATEGORIES)
    # The same posting from two categories is returned once.
    assert len(jobs) == 2


# --- RemoteOK ----------------------------------------------------------------------------------


def test_remoteok_parse_skips_metadata_and_keeps_url_as_given(load_fixture: Load) -> None:
    payload = load_fixture("remoteok.json")
    jobs = remoteok.parse(payload)

    assert len(jobs) == len(payload) - 1  # first element is the legal/metadata entry
    job = jobs[1]
    assert job.source == "remoteok"
    assert job.external_id == "1138194"
    assert job.company_name == "ElevenLabs"
    assert job.title == "Account Manager - UK/I"
    assert job.location == "UK Only"
    assert job.remote is True
    assert job.url == payload[2]["url"]  # stored exactly as given (link-back requirement)
    assert job.posted_at == datetime(2026, 11, 26, 14, 40, 47, tzinfo=UTC)
    assert job.description_text.startswith("About ElevenLabs")


@respx.mock
def test_remoteok_fetch_sends_descriptive_user_agent(load_fixture: Load) -> None:
    route = respx.get("https://remoteok.com/api").mock(
        return_value=httpx.Response(200, json=load_fixture("remoteok.json"))
    )
    with make_client() as client:
        remoteok.fetch(client)
    assert "jobradar-ai" in route.calls[0].request.headers["User-Agent"]


# --- Jooble ------------------------------------------------------------------------------------


def test_jooble_parse(load_fixture: Load) -> None:
    jobs = jooble.parse(load_fixture("jooble.json"))

    assert len(jobs) == 3
    first, second, third = jobs
    assert first.source == "jooble"
    assert first.external_id == "-7012345678901234567"
    assert first.company_name == "Infosys Limited"
    assert first.title == "Generative AI Engineer"
    assert first.location == "Chennai, Tamil Nadu"
    assert first.remote is False
    assert first.url.startswith("https://jooble.org/desc/")
    # Jooble sends 7 fractional digits, which datetime.fromisoformat rejects untrimmed.
    assert first.posted_at == datetime(2026, 11, 26, tzinfo=UTC)
    assert "LangChain" in first.description_text and "<b>" not in first.description_text
    assert second.remote is True
    assert second.posted_at == datetime(2026, 11, 25, 8, 30, 12, 123456, tzinfo=UTC)
    assert third.company_name == "Unknown" and third.posted_at is None


@respx.mock
def test_jooble_fetch_posts_each_query_location_pair(load_fixture: Load) -> None:
    route = respx.post("https://jooble.org/api/KEY").mock(
        return_value=httpx.Response(200, json=load_fixture("jooble.json"))
    )
    with make_client() as client:
        jobs = jooble.fetch(
            client, api_key="KEY", queries=["AI engineer", "LLM engineer"], locations=["Chennai"]
        )
    bodies = [json.loads(c.request.content) for c in route.calls]
    assert bodies == [
        {"keywords": "AI engineer", "location": "Chennai, India"},
        {"keywords": "LLM engineer", "location": "Chennai, India"},
    ]
    assert len(jobs) == 6  # every fixture job is in India


def test_jooble_disabled_without_key(caplog: pytest.LogCaptureFixture) -> None:
    with make_client() as client, caplog.at_level(logging.INFO):
        assert jooble.fetch(client, api_key=None, queries=["x"], locations=["y"]) == []
    assert "Jooble disabled: no API key" in caplog.text


# --- Adzuna (now optional) ---------------------------------------------------------------------


@pytest.mark.parametrize(("app_id", "app_key"), [("", "k"), ("id", ""), (None, None)])
def test_adzuna_disabled_without_credentials(
    app_id: str | None, app_key: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    with make_client() as client, caplog.at_level(logging.INFO):
        jobs = adzuna.fetch(
            client, app_id=app_id, app_key=app_key, country="in", what="AI", where="Chennai"
        )
    assert jobs == []
    assert "Adzuna disabled: no credentials" in caplog.text


# --- Workday -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Posted Today", NOW),
        ("Posted Yesterday", NOW - timedelta(days=1)),
        ("Posted 3 Days Ago", NOW - timedelta(days=3)),
        ("Posted 1 Day Ago", NOW - timedelta(days=1)),
        ("Posted 30+ Days Ago", NOW - timedelta(days=30)),
        ("posted 7 days ago", NOW - timedelta(days=7)),
        ("", None),
        (None, None),
        ("Recently", None),
    ],
)
def test_workday_parse_posted_on(text: str | None, expected: datetime | None) -> None:
    assert workday.parse_posted_on(text, now=NOW) == expected


ACCENTURE = Company(
    name="Accenture", source="workday", board_token="accenture/wd103/AccentureCareers"
)
WD_BASE = "https://accenture.wd103.myworkdayjobs.com/wday/cxs/accenture/AccentureCareers"


def test_company_workday_parts() -> None:
    assert ACCENTURE.workday_parts() == ("accenture", "wd103", "AccentureCareers")


def test_workday_parse_detail(load_fixture: Load) -> None:
    listing = load_fixture("workday_list.json")["jobPostings"][0]
    job = workday.parse_job(
        listing, load_fixture("workday_detail.json"), company=ACCENTURE, now=NOW
    )
    assert job.source == "workday"
    assert job.external_id == "/job/Singapore/AI-Engineer_14660676"
    assert job.company_name == "Accenture"
    assert job.title == "AI Engineer"
    assert job.location == "Singapore"
    assert job.url == (
        "https://accenture.wd103.myworkdayjobs.com/AccentureCareers"
        "/job/Singapore/AI-Engineer_14660676"
    )
    assert job.posted_at == NOW - timedelta(days=30)
    assert job.description_text.startswith("YOU ARE")
    assert job.remote is False  # remoteType "Hybrid"


@respx.mock
def test_workday_fetch_paginates_filters_titles_and_sleeps(load_fixture: Load) -> None:
    listing = load_fixture("workday_list.json")
    page: dict[str, Any] = {
        "total": 45,
        "jobPostings": [
            {**listing["jobPostings"][0], "externalPath": f"/job/City-{i}/AI-Engineer_{i}"}
            for i in range(20)
        ],
    }
    # One posting per page has an excluded title; it must not trigger a detail request.
    page["jobPostings"][0] = {
        **page["jobPostings"][0],
        "title": "Director, AI",
        "externalPath": "/job/X/Director_0",
    }
    last_page = {"total": 45, "jobPostings": page["jobPostings"][:5]}
    list_route = respx.post(f"{WD_BASE}/jobs").mock(
        side_effect=[
            httpx.Response(200, json=page),
            httpx.Response(200, json=page),
            httpx.Response(200, json=last_page),
        ]
    )
    detail_route = respx.get(url__startswith=f"{WD_BASE}/job/").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_detail.json"))
    )
    sleeps: list[float] = []

    with make_client() as client:
        jobs = workday.fetch(
            client,
            ACCENTURE,
            queries=["AI engineer"],
            exclude_title_keywords=["director"],
            sleep=sleeps.append,
            now=NOW,
        )

    bodies = [json.loads(c.request.content) for c in list_route.calls]
    assert [b["offset"] for b in bodies] == [0, 20, 40]
    assert all(b["limit"] == 20 and b["searchText"] == "AI engineer" for b in bodies)
    assert all(b["appliedFacets"] == {} for b in bodies)
    # Same 19 non-director postings repeat across pages; each is fetched once.
    assert len(jobs) == 19
    assert detail_route.call_count == 19
    assert all("Director" not in j.title for j in jobs)
    # 1s pause between every Workday request (3 list + 19 detail).
    assert sleeps == [workday.REQUEST_DELAY_SEC] * (3 + 19)
    assert "Mozilla" in list_route.calls[0].request.headers["User-Agent"]


@respx.mock
def test_workday_fetch_skips_postings_already_stored(load_fixture: Load) -> None:
    listing = load_fixture("workday_list.json")
    respx.post(f"{WD_BASE}/jobs").mock(return_value=httpx.Response(200, json=listing))
    detail_route = respx.get(url__startswith=f"{WD_BASE}/job/").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_detail.json"))
    )
    stored = [(p["externalPath"], p["title"]) for p in listing["jobPostings"][:2]]
    known = {workday.posting_key(title, path) for path, title in stored}
    with make_client() as client:
        jobs = workday.fetch(
            client,
            ACCENTURE,
            queries=["AI engineer"],
            exclude_title_keywords=[],
            known_keys=known,
            sleep=lambda _: None,
        )
    assert [j.external_id for j in jobs] == [listing["jobPostings"][2]["externalPath"]]
    assert detail_route.call_count == 1


def test_workday_posting_key_uses_title_and_location_slug() -> None:
    a = workday.posting_key("AI / ML Engineer", "/job/Bengaluru/AI-ML-Engineer_R001")
    assert a == workday.posting_key("ai / ml engineer ", "/job/Bengaluru/AI-ML-Engineer_R999")
    assert a != workday.posting_key("AI / ML Engineer", "/job/Chennai/AI-ML-Engineer_R001")


@respx.mock
def test_workday_fetch_skips_reposts_with_same_title_and_location(load_fixture: Load) -> None:
    """Re-posts (same title + location, new requisition id) are dropped by the DB's dedupe
    hash, so their ids are never stored. They must be recognised before the detail request."""
    base = load_fixture("workday_list.json")["jobPostings"][0]  # /job/Singapore/AI-Engineer_...
    page = {
        "total": 3,
        "jobPostings": [
            {**base, "externalPath": "/job/Singapore/AI-Engineer_R2"},  # re-post of a stored job
            {**base, "externalPath": "/job/Pune/AI-Engineer_R3"},  # new
            {**base, "externalPath": "/job/Pune/AI-Engineer_R4"},  # re-post within this run
        ],
    }
    respx.post(f"{WD_BASE}/jobs").mock(return_value=httpx.Response(200, json=page))
    detail_route = respx.get(url__startswith=f"{WD_BASE}/job/").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_detail.json"))
    )
    known = {workday.posting_key(base["title"], "/job/Singapore/AI-Engineer_R1")}
    with make_client() as client:
        jobs = workday.fetch(
            client,
            ACCENTURE,
            queries=["AI engineer"],
            exclude_title_keywords=[],
            known_keys=known,
            sleep=lambda _: None,
        )
    assert [j.external_id for j in jobs] == ["/job/Pune/AI-Engineer_R3"]
    assert detail_route.call_count == 1


@respx.mock
def test_workday_fetch_stops_at_three_pages(load_fixture: Load) -> None:
    listing = load_fixture("workday_list.json")["jobPostings"][0]
    page = {
        "total": 2000,
        "jobPostings": [{**listing, "externalPath": f"/job/X/AI_{i}"} for i in range(20)],
    }
    route = respx.post(f"{WD_BASE}/jobs").mock(return_value=httpx.Response(200, json=page))
    respx.get(url__startswith=f"{WD_BASE}/job/").mock(
        return_value=httpx.Response(200, json=load_fixture("workday_detail.json"))
    )
    with make_client() as client:
        workday.fetch(
            client, ACCENTURE, queries=["AI"], exclude_title_keywords=[], sleep=lambda _: None
        )
    assert route.call_count == workday.MAX_PAGES == 3


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("Chennai", "Chennai, India"),
        ("Bengaluru, Karnataka", "Bengaluru, Karnataka, India"),
        ("India", "India"),
        ("Remote", None),
        ("  anywhere ", None),
        ("Singapore", None),
        ("Dubai", None),
    ],
)
def test_jooble_searches_only_indian_places(location: str, expected: str | None) -> None:
    assert jooble.india_search_location(location) == expected


def _job(location: str, remote: bool = False, description: str = "") -> JobIn:
    return JobIn(
        source="jooble",
        external_id=location or "x",
        company_name="Acme",
        title="GenAI Engineer",
        location=location,
        remote=remote,
        url="https://jooble.org/desc/1",
        description_text=description,
    )


def test_jooble_keeps_only_jobs_in_india() -> None:
    assert jooble.in_india(_job("Hyderabad, Telangana"))
    assert jooble.in_india(_job("India"))
    assert jooble.in_india(_job("Remote", remote=True, description="Remote within India only."))
    assert not jooble.in_india(_job("Remote", remote=True, description="US or Canada - Remote"))
    assert not jooble.in_india(_job("Austin, TX"))
    assert not jooble.in_india(_job("Indiana, US"))  # whole words: Indiana is not India


@respx.mock
def test_jooble_uses_the_configured_host_skips_remote_and_drops_foreign_results() -> None:
    payload = {
        "jobs": [
            {"id": 1, "title": "GenAI Dev", "company": "A", "location": "Chennai, Tamil Nadu",
             "link": "https://in.jooble.org/desc/1", "snippet": "", "updated": None},
            {"id": 2, "title": "GenAI Dev", "company": "B", "location": "New York, NY",
             "link": "https://in.jooble.org/desc/2", "snippet": "", "updated": None},
        ]
    }  # fmt: skip
    route = respx.post("https://in.jooble.org/api/KEY").mock(
        return_value=httpx.Response(200, json=payload)
    )
    with make_client() as client:
        jobs = jooble.fetch(
            client,
            api_key="KEY",
            queries=["GenAI developer"],
            locations=["Chennai", "Remote", "chennai", "Singapore"],
            host="in.jooble.org",
        )
    bodies = [json.loads(c.request.content) for c in route.calls]
    assert bodies == [{"keywords": "GenAI developer", "location": "Chennai, India"}]
    assert [j.company_name for j in jobs] == ["A"]
