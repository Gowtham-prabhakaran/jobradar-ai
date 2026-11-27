"""Jooble REST API: https://jooble.org/api/about (free key on request)."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import httpx

from jobradar.sources.common import looks_remote, parse_iso_datetime, strip_html
from jobradar.sources.http import post_json, safe_error
from jobradar.sources.models import JobIn

logger = logging.getLogger(__name__)

URL = "https://jooble.org/api/{key}"


def parse(payload: dict[str, Any]) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload.get("jobs", []):
        title = strip_html(raw.get("title"))
        location = (raw.get("location") or "").strip()
        jobs.append(
            JobIn(
                source="jooble",
                external_id=str(raw["id"]),
                company_name=(raw.get("company") or "").strip() or "Unknown",
                title=title,
                location=location,
                remote=looks_remote(title, location, raw.get("type")),
                url=raw["link"],
                description_text=strip_html(raw.get("snippet")),
                posted_at=parse_iso_datetime(raw.get("updated")),
            )
        )
    return jobs


def fetch(
    client: httpx.Client,
    *,
    api_key: str | None,
    queries: Sequence[str],
    locations: Sequence[str],
) -> list[JobIn]:
    """One POST per (query, location); a failed search is logged and skipped."""
    if not api_key:
        logger.info("Jooble disabled: no API key")
        return []
    jobs: list[JobIn] = []
    for query in queries:
        for location in locations:
            try:
                payload = post_json(
                    client, URL.format(key=api_key), {"keywords": query, "location": location}
                )
            except Exception as exc:  # the URL holds the key: log only a safe description
                logger.warning(
                    "Skipping Jooble search %r in %r: %s", query, location, safe_error(exc)
                )
                continue
            jobs.extend(parse(payload))
    return jobs
