"""CLI entry point: ``uv run python -m jobradar.main [--fetch-only | --dry-run]``.

Default: the full LangGraph pipeline (fetch -> filter -> Gemini rank -> Telegram digest).
--dry-run: same pipeline, but no matches are written, nothing is sent and no jobs are deleted;
           the digest is printed instead.
--fetch-only: fetch and store new jobs; no LLM calls, no notifications.
"""

from __future__ import annotations

import argparse
import io
import logging
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from functools import partial

import httpx

from jobradar.companies_config import (
    SearchSettings,
    load_companies_config,
    resolve_search_settings,
)
from jobradar.config import Settings, get_settings
from jobradar.db import repo
from jobradar.embed.embedder import embed
from jobradar.graph.build import build_graph
from jobradar.graph.nodes import Deps, source_settings
from jobradar.graph.state import PipelineState
from jobradar.llm.gemini_client import GeminiClient
from jobradar.llm.schemas import ResumeProfile
from jobradar.notify.telegram import send_message
from jobradar.resume.profile import apply_overrides, needs_reembed, summary_text
from jobradar.sources.http import safe_error
from jobradar.sources.registry import fetch_all
from jobradar.tracing import flush_tracing, init_tracing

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
    parser.add_argument(
        "--backfill-days",
        type=int,
        metavar="N",
        help="Also rank stored jobs first seen in the last N days that have no match yet "
        "(one-time catch-up; same filters and Gemini cap).",
    )
    return parser


def use_utf8_stdout() -> None:
    """Windows consoles and redirected output default to cp1252, which cannot print the digest's
    emoji (a dry run failed on 🎯). Switch stdout/stderr to UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and stream.encoding.lower() != "utf-8":
            stream.reconfigure(encoding="utf-8", errors="replace")


def describe_error(exc: BaseException) -> str:
    """Error text for the runs table and logs; HTTP errors never include URLs (keys)."""
    if isinstance(exc, httpx.HTTPError):
        return safe_error(exc)
    return f"{type(exc).__name__}: {exc}"[:500]


def search_settings() -> SearchSettings:
    """Settings saved in the dashboard, falling back to companies.yaml before the first save."""
    return resolve_search_settings(load_companies_config(), repo.get_search_settings())


def refresh_edited_profile(*, dry_run: bool) -> bool:
    """Re-embed the profile when the owner edited it in the dashboard since the last embedding."""
    row = repo.get_profile()
    if not row or not needs_reembed(row):
        return False
    profile = apply_overrides(ResumeProfile.model_validate(row["parsed"]), row.get("overrides"))
    if dry_run:
        logger.info("Profile was edited in the dashboard; a real run will re-embed it")
        return False
    summary = summary_text(profile)
    repo.set_profile_embedding(summary, embed([summary])[0])
    logger.info("Profile edited in the dashboard: summary and embedding rebuilt")
    return True


def run_fetch_only() -> int:
    settings = get_settings()
    companies_file = search_settings()
    companies = repo.get_active_companies()
    if not companies:
        logger.warning("No active companies in the DB; run scripts/seed_companies.py first")

    run_id = repo.start_run()
    try:
        jobs = fetch_all(companies, source_settings(settings, companies_file, repo))
        new_ids = repo.upsert_jobs(jobs)
    except Exception as exc:
        repo.finish_run(run_id, status="failed", error=describe_error(exc))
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


def _telegram_sender(settings: Settings) -> partial[None] | None:
    if not (settings.telegram_bot_token and settings.telegram_chat_id):
        return None
    return partial(
        send_message, settings.telegram_bot_token.get_secret_value(), settings.telegram_chat_id
    )


def run_pipeline(*, dry_run: bool, backfill_days: int | None = None) -> int:
    settings = get_settings()
    init_tracing(settings)
    gemini = GeminiClient(settings, max_calls=settings.max_normalize + settings.max_rerank)
    refresh_edited_profile(dry_run=dry_run)
    deps = Deps(
        settings=settings,
        companies=search_settings(),
        repo=repo,
        gemini=gemini,
        embed=embed,
        fetch_jobs=fetch_all,
        send_telegram=None if dry_run else _telegram_sender(settings),
        now=lambda: datetime.now(UTC),
    )
    started_at = datetime.now(UTC)
    inputs: PipelineState = {
        "run_id": "",
        "dry_run": dry_run,
        "started_at": started_at.isoformat(),
    }
    if backfill_days:
        inputs["backfill_since"] = (started_at - timedelta(days=backfill_days)).isoformat()
    run_id = repo.start_run()
    inputs["run_id"] = run_id
    try:
        state = build_graph(deps).invoke(inputs)
    except Exception as exc:
        logger.error("Run %s failed: %s", run_id, describe_error(exc))
        repo.finish_run(
            run_id, status="failed", gemini_calls=gemini.calls, error=describe_error(exc)
        )
        raise
    finally:
        flush_tracing()
    logger.info(
        "Run %s: fetched %d, new %d, re-ranked %d, notified %d, Gemini calls %d, deleted %d",
        run_id,
        state.get("jobs_fetched", 0),
        len(state.get("new_job_ids", [])),
        state.get("reranked", 0),
        state.get("notified", 0),
        gemini.calls,
        state.get("deleted_old_jobs", 0),
    )
    if dry_run:
        print("\n--- Digest preview (not sent) ---\n" + state.get("digest", "(no new jobs)"))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    use_utf8_stdout()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    if args.fetch_only:
        if args.backfill_days:
            build_parser().error("--backfill-days cannot be used with --fetch-only")
        return run_fetch_only()
    if args.backfill_days is not None and args.backfill_days < 1:
        build_parser().error("--backfill-days must be at least 1")
    return run_pipeline(dry_run=args.dry_run, backfill_days=args.backfill_days)


if __name__ == "__main__":
    raise SystemExit(main())
