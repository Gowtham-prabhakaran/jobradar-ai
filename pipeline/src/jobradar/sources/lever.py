"""Lever postings API: https://github.com/lever/postings-api"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from jobradar.sources.common import MAX_DESCRIPTION_CHARS, looks_remote, strip_html
from jobradar.sources.http import get_json
from jobradar.sources.models import Company, JobIn

URL = "https://api.lever.co/v0/postings/{token}"


def _location(categories: dict[str, Any]) -> str:
    all_locations = [loc.strip() for loc in categories.get("allLocations") or [] if loc]
    if all_locations:
        return "; ".join(all_locations)
    return (categories.get("location") or "").strip()


def _description(raw: dict[str, Any]) -> str:
    parts: list[str] = [raw.get("descriptionPlain") or strip_html(raw.get("description"))]
    for section in raw.get("lists") or []:
        parts.append(section.get("text") or "")
        parts.append(strip_html(section.get("content")))
    parts.append(raw.get("additionalPlain") or strip_html(raw.get("additional")))
    return "\n".join(p.strip() for p in parts if p and p.strip())[:MAX_DESCRIPTION_CHARS]


def _posted_at(created_ms: Any) -> datetime | None:
    if isinstance(created_ms, int | float):
        return datetime.fromtimestamp(created_ms / 1000, tz=UTC)
    return None


def parse(payload: list[dict[str, Any]], company_name: str) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload:
        location = _location(raw.get("categories") or {})
        workplace = (raw.get("workplaceType") or "").lower()
        jobs.append(
            JobIn(
                source="lever",
                external_id=str(raw["id"]),
                company_name=company_name,
                title=raw["text"].strip(),
                location=location,
                remote=workplace == "remote" or looks_remote(location),
                url=raw["hostedUrl"],
                description_text=_description(raw),
                posted_at=_posted_at(raw.get("createdAt")),
            )
        )
    return jobs


def fetch(client: httpx.Client, company: Company) -> list[JobIn]:
    payload = get_json(client, URL.format(token=company.board_token), params={"mode": "json"})
    return parse(payload, company.name)
