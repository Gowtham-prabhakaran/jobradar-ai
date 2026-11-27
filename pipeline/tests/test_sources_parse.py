from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from jobradar.sources import adzuna, ashby, greenhouse, lever

Load = Callable[[str], Any]


def test_greenhouse_parse(load_fixture: Load) -> None:
    jobs = greenhouse.parse(load_fixture("greenhouse.json"), company_name="Groww")

    assert len(jobs) == 2
    job = jobs[0]
    assert job.source == "greenhouse"
    assert job.external_id == "4970739101"
    assert job.company_name == "Groww"
    assert job.title == "Assistant Manager - Internal Audit"
    assert job.location == "Bengaluru-VTP, India"
    assert job.remote is False
    assert job.url == "https://job-boards.eu.greenhouse.io/groww/jobs/4970739101"
    assert job.posted_at == datetime(2026, 9, 14, 7, 49, 28, tzinfo=UTC)
    assert job.description_text.startswith("About Groww:")
    assert "<" not in job.description_text and "&lt;" not in job.description_text


def test_lever_parse(load_fixture: Load) -> None:
    jobs = lever.parse(load_fixture("lever.json"), company_name="FamPay")

    assert len(jobs) == 2
    job = jobs[0]
    assert job.source == "lever"
    assert job.external_id == "cf014ef0-218a-4041-a238-ff91c7b9a5bc"
    assert job.company_name == "FamPay"
    assert job.title == "Backend Engineering Intern"
    assert job.location == "Bengaluru"
    assert job.remote is False
    assert job.url == "https://jobs.lever.co/fampay/cf014ef0-218a-4041-a238-ff91c7b9a5bc"
    assert job.posted_at == datetime.fromtimestamp(1795683298286 / 1000, tz=UTC)
    assert job.description_text.startswith("About this Role")
    # List sections (requirements) are part of the description.
    assert "Must Haves" in job.description_text


def test_lever_remote_from_workplace_type() -> None:
    payload = [
        {
            "id": "r1",
            "text": "AI Engineer",
            "categories": {"location": "India", "allLocations": ["India"]},
            "hostedUrl": "https://jobs.lever.co/x/r1",
            "createdAt": 1795683298286,
            "workplaceType": "remote",
            "descriptionPlain": "Work from anywhere.",
            "lists": [],
        }
    ]
    assert lever.parse(payload, company_name="X")[0].remote is True


def test_ashby_parse(load_fixture: Load) -> None:
    jobs = ashby.parse(load_fixture("ashby.json"), company_name="Atlan")

    assert len(jobs) == 2
    job = jobs[0]
    assert job.source == "ashby"
    assert job.external_id == "c6bb032c-6ac8-4b59-915c-d59b6f3a86f8"
    assert job.company_name == "Atlan"
    assert job.title == "AI Native Builder/Architect"
    assert job.location == "India"
    assert job.remote is True
    assert job.url == "https://jobs.ashbyhq.com/atlan/c6bb032c-6ac8-4b59-915c-d59b6f3a86f8"
    assert job.posted_at == datetime(2026, 10, 26, 9, 57, 21, 274000, tzinfo=UTC)
    assert job.description_text


def test_ashby_skips_unlisted_and_joins_secondary_locations() -> None:
    payload = {
        "jobs": [
            {
                "id": "a",
                "title": "Hidden",
                "location": "Chennai",
                "isListed": False,
                "jobUrl": "https://jobs.ashbyhq.com/x/a",
            },
            {
                "id": "b",
                "title": "LLM Engineer",
                "location": "Bengaluru",
                "secondaryLocations": [{"location": "Chennai"}],
                "isListed": True,
                "isRemote": False,
                "jobUrl": "https://jobs.ashbyhq.com/x/b",
                "descriptionPlain": "Build agents.",
            },
        ]
    }
    jobs = ashby.parse(payload, company_name="X")
    assert [j.external_id for j in jobs] == ["b"]
    assert jobs[0].location == "Bengaluru; Chennai"


def test_adzuna_parse(load_fixture: Load) -> None:
    jobs = adzuna.parse(load_fixture("adzuna.json"))

    assert len(jobs) == 2
    first, second = jobs
    assert first.source == "adzuna"
    assert first.external_id == "5012345678"
    assert first.company_name == "Example Labs"
    assert first.title == "AI Engineer - LLM Applications"
    assert first.location == "Chennai, Tamil Nadu"
    assert first.remote is False
    assert first.url == "https://www.adzuna.in/land/ad/5012345678?se=fixture&v=1"
    assert first.posted_at == datetime(2026, 11, 26, 8, 15, 2, tzinfo=UTC)
    assert "LangChain & deploy" in first.description_text
    # Missing company falls back to a placeholder; "remote" in the title marks it remote.
    assert second.company_name == "Unknown"
    assert second.remote is True
