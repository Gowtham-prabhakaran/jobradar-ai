"""Generic Workday career-site fetcher (the public JSON API behind *.myworkdayjobs.com).

List:   POST https://{tenant}.{wd_host}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs
Detail: GET  https://{tenant}.{wd_host}.myworkdayjobs.com/wday/cxs/{tenant}/{site}{externalPath}
Public: https://{tenant}.{wd_host}.myworkdayjobs.com/{site}{externalPath}

Requests are paced (1 s apart) and details are fetched only for titles that pass the rule filter.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable, Collection, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from jobradar.sources.common import looks_remote, strip_html
from jobradar.sources.http import BROWSER_USER_AGENT, get_json, post_json, safe_error
from jobradar.sources.models import Company, JobIn
from jobradar.sources.watchlist import title_allowed

logger = logging.getLogger(__name__)

PAGE_SIZE = 20
MAX_PAGES = 3
REQUEST_DELAY_SEC = 1.0
HEADERS = {"User-Agent": BROWSER_USER_AGENT, "Accept": "application/json"}

_DAYS_AGO = re.compile(r"posted\s+(\d+)\+?\s+days?\s+ago", re.IGNORECASE)


def _urls(company: Company) -> tuple[str, str]:
    tenant, wd_host, site = company.workday_parts()
    host = f"https://{tenant}.{wd_host}.myworkdayjobs.com"
    return f"{host}/wday/cxs/{tenant}/{site}", f"{host}/{site}"


def posting_key(title: str, external_path: str) -> str:
    """Identity of a posting before its detail is fetched: title + the location slug in its path.

    ``/job/<Location-Slug>/<Title-Slug>_<ReqId>``: re-posts of one role in one city get new
    requisition ids but the same title and slug. The DB's dedupe hash (company|title|location)
    drops them, so their ids are never stored; matching on this key skips them up front.
    """
    parts = external_path.strip("/").split("/")
    location_slug = parts[1].lower() if len(parts) > 2 else ""
    return f"{title.strip().lower()}|{location_slug}"


def parse_posted_on(text: str | None, now: datetime) -> datetime | None:
    """Turn Workday's "Posted Today / Yesterday / N Days Ago / 30+ Days Ago" into a datetime."""
    if not text:
        return None
    lowered = text.strip().lower()
    if lowered == "posted today":
        return now
    if lowered == "posted yesterday":
        return now - timedelta(days=1)
    match = _DAYS_AGO.fullmatch(lowered)
    if match:
        return now - timedelta(days=int(match.group(1)))
    return None


def parse_job(
    listing: dict[str, Any],
    detail: dict[str, Any] | None,
    *,
    company: Company,
    now: datetime,
) -> JobIn:
    _, public_base = _urls(company)
    info = (detail or {}).get("jobPostingInfo") or {}
    location = (info.get("location") or listing.get("locationsText") or "").strip()
    remote_type = (info.get("remoteType") or "").lower()
    path = listing["externalPath"]
    return JobIn(
        source="workday",
        external_id=path,
        company_name=company.name,
        title=listing["title"].strip(),
        location=location,
        remote=remote_type == "remote" or looks_remote(location),
        url=f"{public_base}{path}",
        description_text=strip_html(info.get("jobDescription")),
        posted_at=parse_posted_on(listing.get("postedOn") or info.get("postedOn"), now),
    )


def fetch(
    client: httpx.Client,
    company: Company,
    *,
    queries: Sequence[str],
    exclude_title_keywords: Sequence[str],
    known_keys: Collection[str] = frozenset(),
    sleep: Callable[[float], None] = time.sleep,
    now: datetime | None = None,
) -> list[JobIn]:
    """Search, then fetch details only for new postings that pass the title rule.

    ``known_keys`` are ``posting_key`` values of stored jobs. Matching postings (already stored,
    or re-posts of a stored role) are skipped, so daily runs need only a few detail requests.
    """
    now = now or datetime.now(UTC)
    api_base, _ = _urls(company)
    seen_keys = set(known_keys)

    # 1) Search: up to MAX_PAGES pages per query; collect unique postings that pass the title rule.
    listings: dict[str, dict[str, Any]] = {}
    for query in queries:
        for page in range(MAX_PAGES):
            offset = page * PAGE_SIZE
            body = {"appliedFacets": {}, "limit": PAGE_SIZE, "offset": offset, "searchText": query}
            data = post_json(client, f"{api_base}/jobs", body, headers=HEADERS)
            sleep(REQUEST_DELAY_SEC)
            postings = data.get("jobPostings") or []
            for posting in postings:
                path = posting.get("externalPath")
                title = posting.get("title", "")
                if not path or not title_allowed(title, exclude_title_keywords):
                    continue
                key = posting_key(title, path)
                if key not in seen_keys:  # also collapses re-posts within this run
                    seen_keys.add(key)
                    listings[path] = posting
            if len(postings) < PAGE_SIZE or offset + PAGE_SIZE >= int(data.get("total") or 0):
                break

    # 2) Details (description, location) only for the postings kept above.
    jobs: list[JobIn] = []
    for path, posting in listings.items():
        detail: dict[str, Any] | None
        try:
            detail = get_json(client, f"{api_base}{path}", headers=HEADERS)
        except Exception as exc:  # keep the posting without a description
            logger.warning(
                "Workday detail failed for %s %s: %s", company.name, path, safe_error(exc)
            )
            detail = None
        sleep(REQUEST_DELAY_SEC)
        jobs.append(parse_job(posting, detail, company=company, now=now))
    return jobs
