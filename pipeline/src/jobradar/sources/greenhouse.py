"""Greenhouse job board API: https://developers.greenhouse.io/job-board.html"""

from __future__ import annotations

from typing import Any

import httpx

from jobradar.sources.common import looks_remote, parse_iso_datetime, strip_html
from jobradar.sources.http import get_json
from jobradar.sources.models import Company, JobIn

URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


def parse(payload: dict[str, Any], company_name: str) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload.get("jobs", []):
        location = ((raw.get("location") or {}).get("name") or "").strip()
        jobs.append(
            JobIn(
                source="greenhouse",
                external_id=str(raw["id"]),
                company_name=company_name,
                title=raw["title"].strip(),
                location=location,
                remote=looks_remote(location),
                url=raw["absolute_url"],
                description_text=strip_html(raw.get("content")),
                posted_at=parse_iso_datetime(raw.get("first_published") or raw.get("updated_at")),
            )
        )
    return jobs


def fetch(client: httpx.Client, company: Company) -> list[JobIn]:
    payload = get_json(client, URL.format(token=company.board_token), params={"content": "true"})
    return parse(payload, company.name)
