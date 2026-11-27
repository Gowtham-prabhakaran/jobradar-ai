"""Remotive public API: https://remotive.com/api-documentation

Terms: link back to the Remotive job URL and credit Remotive as the source; request the API at
most ~4 times a day.
"""

from __future__ import annotations

from typing import Any

import httpx

from jobradar.sources.common import parse_iso_datetime, strip_html
from jobradar.sources.http import get_json
from jobradar.sources.models import JobIn

URL = "https://remotive.com/api/remote-jobs"
# DECISION: one request per category instead of one per search query. Remotive asks for at most
# ~4 requests a day and blocks excessive use; a category feed returns every job in it, and the
# rule + vector filters do the keyword matching locally.
CATEGORIES = ("software-dev", "data")


def parse(payload: dict[str, Any]) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload.get("jobs", []):
        jobs.append(
            JobIn(
                source="remotive",
                external_id=str(raw["id"]),
                company_name=(raw.get("company_name") or "").strip() or "Unknown",
                title=strip_html(raw.get("title")),
                location=(raw.get("candidate_required_location") or "").strip(),
                remote=True,  # Remotive only lists remote jobs
                url=raw["url"],
                description_text=strip_html(raw.get("description")),
                posted_at=parse_iso_datetime(raw.get("publication_date")),
            )
        )
    return jobs


def fetch(client: httpx.Client) -> list[JobIn]:
    seen: dict[str, JobIn] = {}
    for category in CATEGORIES:
        for job in parse(get_json(client, URL, params={"category": category})):
            seen.setdefault(job.external_id, job)
    return list(seen.values())
