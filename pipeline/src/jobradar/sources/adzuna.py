"""Adzuna search API: https://developer.adzuna.com/docs/search"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from jobradar.sources.common import looks_remote, parse_iso_datetime, strip_html
from jobradar.sources.http import get_json
from jobradar.sources.models import JobIn

logger = logging.getLogger(__name__)

URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
RESULTS_PER_PAGE = 50
MAX_DAYS_OLD = 2
# Free tier allows a limited number of calls per day; 2 pages x 12 searches stays well inside it.
MAX_PAGES = 2


def parse(payload: dict[str, Any]) -> list[JobIn]:
    jobs: list[JobIn] = []
    for raw in payload.get("results", []):
        title = strip_html(raw.get("title"))
        location = ((raw.get("location") or {}).get("display_name") or "").strip()
        description = strip_html(raw.get("description"))
        company = ((raw.get("company") or {}).get("display_name") or "").strip() or "Unknown"
        jobs.append(
            JobIn(
                source="adzuna",
                external_id=str(raw["id"]),
                company_name=company,
                title=title,
                location=location,
                remote=looks_remote(title, location),
                url=raw["redirect_url"],
                description_text=description,
                posted_at=parse_iso_datetime(raw.get("created")),
            )
        )
    return jobs


def search_params(app_id: str, app_key: str, what: str, where: str) -> dict[str, Any]:
    params: dict[str, Any] = {
        "app_id": app_id,
        "app_key": app_key,
        "what": what,
        "max_days_old": MAX_DAYS_OLD,
        "results_per_page": RESULTS_PER_PAGE,
        "content-type": "application/json",
    }
    # DECISION: Adzuna's `where` is a geographic filter, so "remote" is not a place. For a remote
    # search we drop `where` and add "remote" to the keywords instead.
    if where.strip().lower() == "remote":
        params["what"] = f"{what} remote"
    else:
        params["where"] = where
    return params


def fetch(
    client: httpx.Client,
    *,
    app_id: str | None,
    app_key: str | None,
    country: str,
    what: str,
    where: str,
) -> list[JobIn]:
    if not (app_id and app_key):
        logger.info("Adzuna disabled: no credentials")
        return []
    jobs: list[JobIn] = []
    params = search_params(app_id, app_key, what, where)
    for page in range(1, MAX_PAGES + 1):
        payload = get_json(client, URL.format(country=country, page=page), params=params)
        batch = parse(payload)
        jobs.extend(batch)
        if len(batch) < RESULTS_PER_PAGE:
            break
    return jobs
