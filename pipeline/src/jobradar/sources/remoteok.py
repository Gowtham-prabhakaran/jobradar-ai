"""Remote OK public API: https://remoteok.com/api

Terms (first element of the response): link back to the Remote OK job URL and mention Remote OK
as the source. The URL is therefore stored exactly as given.
"""

from __future__ import annotations

from typing import Any

import httpx

from jobradar.sources.common import parse_iso_datetime, strip_html
from jobradar.sources.http import USER_AGENT, get_json
from jobradar.sources.models import JobIn

URL = "https://remoteok.com/api"


def parse(payload: list[dict[str, Any]]) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload:
        if "id" not in raw:  # the first element is legal notice/metadata, not a job
            continue
        jobs.append(
            JobIn(
                source="remoteok",
                external_id=str(raw["id"]),
                company_name=(raw.get("company") or "").strip() or "Unknown",
                title=strip_html(raw.get("position")),
                location=(raw.get("location") or "").strip(),
                remote=True,  # Remote OK only lists remote jobs
                url=raw["url"],
                description_text=strip_html(raw.get("description")),
                posted_at=parse_iso_datetime(raw.get("date")),
            )
        )
    return jobs


def fetch(client: httpx.Client) -> list[JobIn]:
    payload = get_json(client, URL, headers={"User-Agent": USER_AGENT})
    return parse(payload)
