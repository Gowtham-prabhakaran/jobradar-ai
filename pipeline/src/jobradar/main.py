"""CLI entry point: ``uv run python -m jobradar.main [--fetch-only | --dry-run]``."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

from jobradar.companies_config import CompaniesConfig, load_companies_config
from jobradar.config import Settings, get_settings
from jobradar.db import repo
from jobradar.sources import workday
from jobradar.sources.registry import SourceSettings, fetch_all

logger = logging.getLogger("jobradar")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jobradar", description="Run the JobRadar pipeline.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--fetch-only",
        action="store_true",
        help="Fetch and store new jobs only; no LLM calls, no notifications.",
    )
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Run the full pipeline without sending Telegram or writing matches.",
    )
    return parser


def source_settings(settings: Settings, companies: CompaniesConfig) -> SourceSettings:
    return SourceSettings(
        search_queries=companies.search_queries,
        locations=companies.locations,
        exclude_title_keywords=companies.exclude_title_keywords,
        watchlist=companies.aggregator_company_watchlist,
        adzuna_app_id=settings.adzuna_app_id,
        adzuna_app_key=(
            settings.adzuna_app_key.get_secret_value() if settings.adzuna_app_key else None
        ),
        adzuna_country=settings.adzuna_country,
        jooble_api_key=(
            settings.jooble_api_key.get_secret_value() if settings.jooble_api_key else None
        ),
        known_workday_keys=frozenset(
            workday.posting_key(title, path) for path, title in repo.known_postings("workday")
        ),
    )


def run_fetch_only() -> int:
    settings = get_settings()
    companies_file = load_companies_config()
    companies = repo.get_active_companies()
    if not companies:
        logger.warning("No active companies in the DB; run scripts/seed_companies.py first")

    run_id = repo.start_run()
    try:
        jobs = fetch_all(companies, source_settings(settings, companies_file))
        new_ids = repo.upsert_jobs(jobs)
    except Exception as exc:
        repo.finish_run(run_id, status="failed", error=f"{type(exc).__name__}: {exc}")
        raise
    repo.finish_run(run_id, status="success", jobs_fetched=len(jobs), jobs_new=len(new_ids))
    logger.info(
        "Run %s: fetched %d jobs from %d boards, %d new",
        run_id,
        len(jobs),
        len(companies),
        len(new_ids),
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )

    if args.fetch_only:
        return run_fetch_only()
    # The full LangGraph pipeline (and --dry-run) is built in Phase 3.
    logger.error("Only --fetch-only is implemented so far (full pipeline arrives in Phase 3).")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
