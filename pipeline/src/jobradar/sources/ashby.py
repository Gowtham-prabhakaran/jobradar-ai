"""Ashby public job board API: https://developers.ashbyhq.com/docs/public-job-posting-api"""

from __future__ import annotations

from typing import Any

import httpx

from jobradar.sources.common import looks_remote, parse_iso_datetime, strip_html
from jobradar.sources.http import get_json
from jobradar.sources.models import Company, JobIn

URL = "https://api.ashbyhq.com/posting-api/job-board/{token}"


def _location(raw: dict[str, Any]) -> str:
    names = [raw.get("location") or ""]
    names += [s.get("location") or "" for s in raw.get("secondaryLocations") or []]
    return "; ".join(n.strip() for n in names if n and n.strip())


def parse(payload: dict[str, Any], company_name: str) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload.get("jobs", []):
        if raw.get("isListed") is False:
            continue
        location = _location(raw)
        remote = bool(raw.get("isRemote")) or (raw.get("workplaceType") or "").lower() == "remote"
        description = strip_html(raw.get("descriptionPlain")) or strip_html(
            raw.get("descriptionHtml")
        )
        jobs.append(
            JobIn(
                source="ashby",
                external_id=str(raw["id"]),
                company_name=company_name,
                title=raw["title"].strip(),
                location=location,
                remote=remote or looks_remote(location),
                url=raw["jobUrl"],
                description_text=description,
                posted_at=parse_iso_datetime(raw.get("publishedAt")),
            )
        )
    return jobs


def fetch(client: httpx.Client, company: Company) -> list[JobIn]:
    payload = get_json(client, URL.format(token=company.board_token))
    return parse(payload, company.name)
