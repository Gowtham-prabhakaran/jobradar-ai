"""Fetch jobs from every configured source; a failing source never fails the run."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor

import httpx
from pydantic import BaseModel

from jobradar.sources import adzuna, ashby, greenhouse, jooble, lever, remoteok, remotive, workday
from jobradar.sources.http import make_client, safe_error
from jobradar.sources.models import Company, JobIn
from jobradar.sources.watchlist import tag_watchlist

logger = logging.getLogger(__name__)

BOARD_FETCHERS: dict[str, Callable[[httpx.Client, Company], list[JobIn]]] = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
}
MAX_WORKERS = 8


class SourceSettings(BaseModel):
    """Everything the fetchers need besides the company list."""

    search_queries: list[str]
    locations: list[str]
    exclude_title_keywords: list[str]
    watchlist: list[str]
    adzuna_app_id: str | None = None
    adzuna_app_key: str | None = None
    adzuna_country: str = "in"
    jooble_api_key: str | None = None
    jooble_host: str = jooble.DEFAULT_HOST
    # workday.posting_key() of stored jobs; their slow, paced detail requests are skipped.
    known_workday_keys: frozenset[str] = frozenset()


def _fetch_company(client: httpx.Client, company: Company, settings: SourceSettings) -> list[JobIn]:
    try:
        if company.source == "workday":
            jobs = workday.fetch(
                client,
                company,
                queries=settings.search_queries,
                exclude_title_keywords=settings.exclude_title_keywords,
                known_keys=settings.known_workday_keys,
            )
        else:
            jobs = BOARD_FETCHERS[company.source](client, company)
    except Exception as exc:  # any board failure is logged and skipped
        logger.warning(
            "Skipping %s (%s/%s): %s",
            company.name,
            company.source,
            company.board_token,
            safe_error(exc),
        )
        return []
    logger.info("Fetched %d jobs from %s (%s)", len(jobs), company.name, company.source)
    return jobs


def _fetch_adzuna(client: httpx.Client, settings: SourceSettings) -> list[JobIn]:
    if not (settings.adzuna_app_id and settings.adzuna_app_key):
        logger.info("Adzuna disabled: no credentials")
        return []
    jobs: list[JobIn] = []
    for query in settings.search_queries:
        for location in settings.locations:
            try:
                batch = adzuna.fetch(
                    client,
                    app_id=settings.adzuna_app_id,
                    app_key=settings.adzuna_app_key,
                    country=settings.adzuna_country,
                    what=query,
                    where=location,
                )
            except Exception as exc:  # the URL holds the key: log only a safe description
                logger.warning("Skipping Adzuna %r in %r: %s", query, location, safe_error(exc))
                continue
            jobs.extend(batch)
    logger.info("Fetched %d jobs from Adzuna", len(jobs))
    return jobs


def _fetch_aggregator(name: str, fetch: Callable[[], list[JobIn]]) -> list[JobIn]:
    try:
        jobs = fetch()
    except Exception as exc:
        logger.warning("Skipping %s: %s", name, safe_error(exc))
        return []
    logger.info("Fetched %d jobs from %s", len(jobs), name)
    return jobs


def fetch_all(companies: Sequence[Company], settings: SourceSettings) -> list[JobIn]:
    """Fetch every active company board concurrently, then the aggregators; tag watchlist jobs."""
    boards = [c for c in companies if c.active and c.source != "aggregator_only"]
    with make_client() as client:
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            per_board = list(pool.map(lambda c: _fetch_company(client, c, settings), boards))
        jobs = [job for batch in per_board for job in batch]
        jobs += _fetch_adzuna(client, settings)
        jobs += _fetch_aggregator(
            "Jooble",
            lambda: jooble.fetch(
                client,
                api_key=settings.jooble_api_key,
                queries=settings.search_queries,
                locations=settings.locations,
                host=settings.jooble_host,
            ),
        )
        jobs += _fetch_aggregator("Remotive", lambda: remotive.fetch(client))
        jobs += _fetch_aggregator("Remote OK", lambda: remoteok.fetch(client))
    tagged = tag_watchlist(jobs, settings.watchlist)
    logger.info("Tagged %d watchlist jobs", sum(j.is_watchlist for j in tagged))
    return tagged
