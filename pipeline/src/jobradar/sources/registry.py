"""Fetch jobs from every configured source; a failing board never fails the run."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor

import httpx
from pydantic import BaseModel

from jobradar.sources import adzuna, ashby, greenhouse, lever
from jobradar.sources.http import make_client
from jobradar.sources.models import BoardSource, Company, JobIn

logger = logging.getLogger(__name__)

BOARD_FETCHERS: dict[BoardSource, Callable[[httpx.Client, Company], list[JobIn]]] = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
}
MAX_WORKERS = 8


class AdzunaSearch(BaseModel):
    what: str
    where: str


class AdzunaConfig(BaseModel):
    app_id: str
    app_key: str
    country: str
    searches: list[AdzunaSearch]


def _fetch_board(client: httpx.Client, company: Company) -> list[JobIn]:
    try:
        jobs = BOARD_FETCHERS[company.source](client, company)
    except Exception as exc:  # any board failure is logged and skipped
        logger.warning(
            "Skipping %s (%s/%s): %s", company.name, company.source, company.board_token, exc
        )
        return []
    logger.info("Fetched %d jobs from %s (%s)", len(jobs), company.name, company.source)
    return jobs


def _fetch_adzuna(client: httpx.Client, config: AdzunaConfig) -> list[JobIn]:
    jobs: list[JobIn] = []
    for search in config.searches:
        try:
            batch = adzuna.fetch(
                client,
                app_id=config.app_id,
                app_key=config.app_key,
                country=config.country,
                what=search.what,
                where=search.where,
            )
        except Exception as exc:  # never let one search fail the run
            logger.warning("Skipping Adzuna search %r in %r: %s", search.what, search.where, exc)
            continue
        logger.info("Fetched %d Adzuna jobs for %r in %r", len(batch), search.what, search.where)
        jobs.extend(batch)
    return jobs


def fetch_all(companies: Sequence[Company], adzuna_config: AdzunaConfig | None) -> list[JobIn]:
    """Fetch every active board concurrently, then run the Adzuna searches."""
    active = [c for c in companies if c.active]
    with make_client() as client:
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
            per_board = list(pool.map(lambda c: _fetch_board(client, c), active))
        jobs = [job for batch in per_board for job in batch]
        if adzuna_config is None:
            logger.info("Adzuna credentials not set; skipping Adzuna")
        else:
            jobs.extend(_fetch_adzuna(client, adzuna_config))
    return jobs
