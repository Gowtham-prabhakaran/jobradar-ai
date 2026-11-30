"""Jooble REST API: https://jooble.org/api/about (free key on request).

India only (owner decision, 2026-11-30). A key works only on the Jooble site it was issued for
(the jooble.org key is refused by in.jooble.org with 403), and jooble.org treats a bare city or
"Remote" as a US search. So every location is sent as "<city>, India", "Remote" is not searched,
and results located outside India are dropped. JOOBLE_HOST switches to in.jooble.org if the owner
gets a key for the India site.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Sequence
from typing import Any

import httpx

from jobradar.sources.common import looks_remote, parse_iso_datetime, strip_html
from jobradar.sources.http import post_json, safe_error
from jobradar.sources.models import JobIn

logger = logging.getLogger(__name__)

URL = "https://{host}/api/{key}"
DEFAULT_HOST = "jooble.org"

_REMOTE_ONLY = re.compile(r"^\s*(remote|anywhere|worldwide|work from home|wfh)\s*$", re.I)
_INDIA = re.compile(
    r"\b(india|bengaluru|bangalore|chennai|hyderabad|pune|mumbai|delhi|new delhi|gurugram|"
    r"gurgaon|noida|kolkata|ahmedabad|kochi|cochin|coimbatore|thiruvananthapuram|trivandrum|"
    r"mysuru|mysore|jaipur|indore|chandigarh|bhubaneswar|visakhapatnam|nagpur|"
    r"karnataka|tamil nadu|telangana|maharashtra|kerala|haryana|uttar pradesh|west bengal|"
    r"gujarat|andhra pradesh|odisha|rajasthan)\b",
    re.I,
)


def india_search_location(location: str) -> str | None:
    """The location to send Jooble: "<Indian city>, India". None for remote-only entries and
    places outside India (Singapore, Dubai, ...), which Jooble does not search."""
    place = location.strip()
    if not place or _REMOTE_ONLY.match(place) or not _INDIA.search(place):
        return None
    return place if re.search(r"\bindia\b", place, re.I) else f"{place}, India"


def in_india(job: JobIn) -> bool:
    """True when the job's location (or, for remote jobs, its description) places it in India."""
    if _INDIA.search(job.location):
        return True
    return job.remote and bool(re.search(r"\bindia\b", job.description_text, re.I))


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
    host: str = DEFAULT_HOST,
) -> list[JobIn]:
    """One POST per (query, Indian location); a failed search is logged and skipped.
    Only jobs located in India are returned."""
    if not api_key:
        logger.info("Jooble disabled: no API key")
        return []
    places = list(
        {p.casefold(): p for p in map(india_search_location, reversed(locations)) if p}.values()
    )[::-1]
    if not places:
        logger.info("Jooble skipped: no Indian search locations (only remote ones)")
        return []
    jobs: list[JobIn] = []
    for query in queries:
        for location in places:
            try:
                payload = post_json(
                    client,
                    URL.format(host=host, key=api_key),
                    {"keywords": query, "location": location},
                )
            except Exception as exc:  # the URL holds the key: log only a safe description
                logger.warning(
                    "Skipping Jooble search %r in %r: %s", query, location, safe_error(exc)
                )
                continue
            jobs.extend(parse(payload))
    kept = [job for job in jobs if in_india(job)]
    if len(kept) < len(jobs):
        logger.info("Jooble: dropped %d results located outside India", len(jobs) - len(kept))
    return kept
