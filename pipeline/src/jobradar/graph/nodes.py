"""LangGraph nodes. Each takes the state plus injected dependencies and returns a state update."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

from jobradar.companies_config import SearchSettings
from jobradar.config import Settings
from jobradar.db.repo import RunStatus
from jobradar.graph.rules import passes_rules
from jobradar.graph.state import PipelineState
from jobradar.llm.gemini_client import (
    GeminiBudgetExceededError,
    GeminiError,
    GeminiOverloadedError,
    GeminiQuotaExhaustedError,
)
from jobradar.llm.prompts import load_prompt
from jobradar.llm.schemas import FitAssessment, JobRequirements, ResumeProfile
from jobradar.notify.telegram import DigestItem, format_digest
from jobradar.resume.profile import apply_overrides
from jobradar.scoring import final_score, parse_vector
from jobradar.sources import workday
from jobradar.sources.models import Company, JobIn
from jobradar.sources.registry import SourceSettings
from jobradar.tracing import traced

logger = logging.getLogger(__name__)

EMBED_DESCRIPTION_CHARS = 2000
DIGEST_MIN_SCORE = 60
DIGEST_SIZE = 10
RETENTION_DAYS = 60
# Matches saved without an llm_score (quota, overload) are re-ranked by later runs for this long.
RETRY_UNSCORED_DAYS = 7


class MissingProfileError(RuntimeError):
    pass


class Repo(Protocol):
    """The subset of ``jobradar.db.repo`` the graph uses (a fake in tests)."""

    def get_active_companies(self) -> list[Company]: ...
    def known_postings(self, source: str) -> frozenset[tuple[str, str]]: ...
    def upsert_jobs(self, jobs: Sequence[JobIn]) -> list[str]: ...
    def get_jobs(self, ids: Sequence[str], columns: str = ...) -> list[dict[str, Any]]: ...
    def set_job_embeddings(self, embeddings: dict[str, list[float]]) -> None: ...
    def unmatched_job_ids(self, since: datetime) -> list[str]: ...
    def unscored_match_job_ids(self, since: datetime) -> list[str]: ...
    def get_profile(self) -> dict[str, Any] | None: ...
    def set_job_normalized(self, job_id: str, normalized: dict[str, Any]) -> None: ...
    def save_match(
        self,
        *,
        job_id: str,
        run_id: str,
        vector_score: float,
        llm_score: int | None = ...,
        verdict: str | None = ...,
        reasons: dict[str, Any] | None = ...,
        prompt_version: str | None = ...,
    ) -> dict[str, Any]: ...
    def unnotified_matches(self, min_llm_score: int, limit: int = ...) -> list[dict[str, Any]]: ...
    def mark_notified(self, match_ids: Sequence[str]) -> None: ...
    def delete_stale_jobs(self, cutoff: datetime) -> int: ...
    def finish_run(
        self,
        run_id: str,
        *,
        status: RunStatus,
        jobs_fetched: int = ...,
        jobs_new: int = ...,
        jobs_reranked: int = ...,
        gemini_calls: int = ...,
        error: str | None = ...,
    ) -> None: ...


class LLM(Protocol):
    fast_model: str
    smart_model: str
    calls: int

    def structured(self, prompt: str, schema: type[Any], *, model: str) -> Any: ...


@dataclass
class Deps:
    settings: Settings
    companies: SearchSettings
    repo: Repo
    gemini: LLM
    embed: Callable[[Sequence[str]], list[list[float]]]
    fetch_jobs: Callable[[list[Company], SourceSettings], list[JobIn]]
    send_telegram: Callable[[str], None] | None
    now: Callable[[], datetime]


def source_settings(settings: Settings, companies: SearchSettings, repo: Repo) -> SourceSettings:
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
        jooble_host=settings.jooble_host,
        known_workday_keys=frozenset(
            workday.posting_key(title, path) for path, title in repo.known_postings("workday")
        ),
    )


# --- nodes -------------------------------------------------------------------------------------


@traced("fetch")
def fetch(state: PipelineState, deps: Deps) -> PipelineState:
    companies = deps.repo.get_active_companies()
    jobs = deps.fetch_jobs(companies, source_settings(deps.settings, deps.companies, deps.repo))
    return {"jobs": jobs, "jobs_fetched": len(jobs)}


@traced("dedupe_store")
def dedupe_store(state: PipelineState, deps: Deps) -> PipelineState:
    new_ids = deps.repo.upsert_jobs(state.get("jobs", []))
    logger.info("Stored %d new jobs", len(new_ids))
    # DECISION: matches saved without an llm_score (Gemini quota or overload) get another chance
    # in every run; without this they were never re-ranked, because they already count as matched.
    retry_ids = deps.repo.unscored_match_job_ids(deps.now() - timedelta(days=RETRY_UNSCORED_DAYS))
    if retry_ids:
        logger.info("Retrying %d matches that have no Gemini score yet", len(retry_ids))
    # Drop the fetched list from state.
    return {"new_job_ids": new_ids, "retry_job_ids": retry_ids, "jobs": []}


def route_after_store(state: PipelineState) -> str:
    has_work = state.get("new_job_ids") or state.get("retry_job_ids") or state.get("backfill_since")
    # DECISION (owner-approved): a quiet day still goes through notify, which sends a short
    # "no new jobs" message, so silence never looks the same as a broken pipeline.
    return "rule_filter" if has_work else "notify"


@traced("rule_filter")
def rule_filter(state: PipelineState, deps: Deps) -> PipelineState:
    ids = list(dict.fromkeys(state.get("new_job_ids", []) + state.get("retry_job_ids", [])))
    if state.get("backfill_since"):
        # One-time backfill: also rank stored jobs from the window that were never matched.
        since = datetime.fromisoformat(state["backfill_since"])
        backlog = deps.repo.unmatched_job_ids(since)
        ids = list(dict.fromkeys(ids + backlog))
        logger.info("Backfill: %d unmatched stored jobs since %s", len(backlog), since.date())
    rows = deps.repo.get_jobs(ids, "id, title, location, remote")
    keep = [
        str(r["id"])
        for r in rows
        if passes_rules(
            r["title"],
            r.get("location") or "",
            bool(r.get("remote")),
            deps.companies.exclude_title_keywords,
            deps.companies.allowed_locations,
            deps.companies.remote_regions,
        )
    ]
    logger.info("Rule filter kept %d of %d jobs", len(keep), len(rows))
    return {"candidate_ids": keep}


@traced("embed_and_vector_filter", as_type="retriever")
def embed_and_vector_filter(state: PipelineState, deps: Deps) -> PipelineState:
    profile = deps.repo.get_profile()
    if not profile or not profile.get("embedding"):
        raise MissingProfileError("No resume profile: run scripts/upload_resume.py first")
    ids = state.get("candidate_ids", [])
    rows = deps.repo.get_jobs(ids, "id, title, description_text") if ids else []
    if not rows:
        return {"vector_scores": {}}

    texts = [
        f"{r['title']}\n{(r.get('description_text') or '')[:EMBED_DESCRIPTION_CHARS]}" for r in rows
    ]
    vectors = deps.embed(texts)
    deps.repo.set_job_embeddings(
        {str(row["id"]): vector for row, vector in zip(rows, vectors, strict=True)}
    )
    # DECISION: cosine is computed here over exactly this run's candidates (vectors are
    # unit-length, so cosine == dot product). Same maths as the match_jobs RPC, but exact and it
    # never re-ranks jobs from earlier runs, which a time-window RPC query would during a backfill.
    profile_vector = parse_vector(profile["embedding"])
    sims = {
        str(row["id"]): sum(a * b for a, b in zip(vector, profile_vector, strict=True))
        for row, vector in zip(rows, vectors, strict=True)
    }
    threshold = deps.settings.vector_min_similarity
    top = _by_score(sims)[: deps.settings.max_normalize]
    scores = {job_id: sims[job_id] for job_id in top if sims[job_id] >= threshold}
    logger.info(
        "Vector filter kept %d of %d candidates (>= %.2f, top %d)",
        len(scores),
        len(rows),
        threshold,
        deps.settings.max_normalize,
    )
    return {"vector_scores": scores}


def _by_score(scores: dict[str, float]) -> list[str]:
    return sorted(scores, key=lambda job_id: -scores[job_id])


def _jobs_by_id(repo: Repo, ids: Sequence[str], columns: str) -> dict[str, dict[str, Any]]:
    if not ids:
        return {}
    return {str(r["id"]): r for r in repo.get_jobs(ids, columns)}


@traced("normalize")
def normalize(state: PipelineState, deps: Deps) -> PipelineState:
    scores = state.get("vector_scores", {})
    prompt = load_prompt("normalize_job")
    rows = _jobs_by_id(
        deps.repo, list(scores), "id, title, company_name, location, description_text, normalized"
    )
    normalized: dict[str, dict[str, Any]] = {}
    for job_id in _by_score(scores):
        row = rows[job_id]
        cached = row.get("normalized")
        if cached and cached.get("prompt_version") == prompt.version:
            normalized[job_id] = cached
            continue
        if deps.gemini.calls >= deps.settings.max_normalize:
            logger.info("Normalise budget (%d calls) reached", deps.settings.max_normalize)
            break
        text = prompt.render(
            title=row["title"],
            company=row.get("company_name") or "",
            location=row.get("location") or "",
            description=row.get("description_text") or "",
        )
        try:
            req: JobRequirements = deps.gemini.structured(
                text, JobRequirements, model=deps.gemini.fast_model
            )
        except (GeminiQuotaExhaustedError, GeminiBudgetExceededError, GeminiOverloadedError) as exc:
            logger.warning("Stopping normalisation: %s", exc)
            break
        except GeminiError as exc:
            logger.warning("Could not normalise job %s: %s", job_id, exc)
            continue
        data = {**req.model_dump(), "prompt_version": prompt.version}
        deps.repo.set_job_normalized(job_id, data)
        normalized[job_id] = data
    return {"normalized": normalized}


def effective_profile(row: dict[str, Any] | None) -> dict[str, Any]:
    """The parsed resume with the owner's dashboard corrections applied (for the rerank prompt)."""
    if not row or not row.get("parsed"):
        return {}
    try:
        parsed = ResumeProfile.model_validate(row["parsed"])
    except ValueError:
        return dict(row["parsed"])
    return apply_overrides(parsed, row.get("overrides")).model_dump()


@traced("rerank")
def rerank(state: PipelineState, deps: Deps) -> PipelineState:
    scores = state.get("vector_scores", {})
    normalized = state.get("normalized", {})
    top = _by_score(scores)[: deps.settings.max_rerank]
    if not top:
        return {"assessments": [], "reranked": 0}
    profile_json = json.dumps(effective_profile(deps.repo.get_profile()), ensure_ascii=False)
    prompt = load_prompt("rerank")
    jobs = {str(r["id"]): r for r in deps.repo.get_jobs(top, "id, title, company_name")}
    quota_left = True
    assessments: list[dict[str, Any]] = []
    for job_id in top:
        fit: FitAssessment | None = None
        requirements = normalized.get(job_id)
        if quota_left and requirements:
            text = prompt.render(
                profile_json=profile_json,
                requirements_json=json.dumps(
                    {k: v for k, v in requirements.items() if k != "prompt_version"},
                    ensure_ascii=False,
                ),
                title=jobs[job_id]["title"],
                company=jobs[job_id].get("company_name") or "",
            )
            try:
                fit = deps.gemini.structured(text, FitAssessment, model=deps.gemini.smart_model)
            except (
                GeminiQuotaExhaustedError,
                GeminiBudgetExceededError,
                GeminiOverloadedError,
            ) as exc:
                logger.warning("Stopping re-rank; saving the rest without llm_score: %s", exc)
                quota_left = False
            except GeminiError as exc:
                logger.warning("Could not re-rank job %s: %s", job_id, exc)
        assessments.append(
            {
                "job_id": job_id,
                "vector_score": scores[job_id],
                "fit": fit.model_dump() if fit else None,
            }
        )
        if not state.get("dry_run"):
            deps.repo.save_match(
                job_id=job_id,
                run_id=state["run_id"],
                vector_score=scores[job_id],
                llm_score=fit.llm_score if fit else None,
                verdict=fit.verdict if fit else None,
                reasons=(
                    {
                        "matched_skills": fit.matched_skills,
                        "missing_skills": fit.missing_skills,
                        "summary": fit.summary,
                    }
                    if fit
                    else None
                ),
                prompt_version=prompt.version if fit else None,
            )
    reranked = sum(1 for a in assessments if a["fit"])
    logger.info("Re-ranked %d of %d jobs", reranked, len(top))
    return {"assessments": assessments, "reranked": reranked}


def _digest_items_from_matches(rows: list[dict[str, Any]]) -> list[tuple[str, DigestItem]]:
    items = []
    for row in rows:
        job = row.get("jobs") or {}
        reasons = row.get("reasons") or {}
        items.append(
            (
                str(row["id"]),
                DigestItem(
                    title=job.get("title") or "",
                    company=job.get("company_name") or "",
                    location=job.get("location") or "",
                    url=job.get("url") or "",
                    source=job.get("source") or "",
                    is_watchlist=bool(job.get("is_watchlist")),
                    llm_score=row.get("llm_score"),
                    final_score=final_score(row.get("llm_score"), float(row["vector_score"])),
                    summary=reasons.get("summary") or "",
                    missing_skills=reasons.get("missing_skills") or [],
                ),
            )
        )
    items.sort(key=lambda pair: -pair[1].final_score)
    return items[:DIGEST_SIZE]


@traced("notify")
def notify(state: PipelineState, deps: Deps) -> PipelineState:
    day = deps.now().date()
    # A backfill re-examines stored jobs, so "no new jobs" would mislead there.
    new_jobs: int | None = (
        None
        if state.get("backfill_since")
        else len(state.get("new_job_ids", [])) + len(state.get("retry_job_ids", []))
    )
    counts = {"new_jobs": new_jobs, "checked": state.get("jobs_fetched")}
    if state.get("dry_run"):
        assessed = [a for a in state.get("assessments", []) if a["fit"]]
        jobs = _jobs_by_id(
            deps.repo,
            [a["job_id"] for a in assessed],
            "id, title, company_name, location, url, source, is_watchlist",
        )
        rows = [
            {
                "id": a["job_id"],
                "llm_score": a["fit"]["llm_score"],
                "vector_score": a["vector_score"],
                "reasons": a["fit"],
                "jobs": jobs[a["job_id"]],
            }
            for a in assessed
            if a["fit"]["llm_score"] >= DIGEST_MIN_SCORE
        ]
        items = _digest_items_from_matches(rows)
        return {"digest": format_digest([i for _, i in items], day=day, **counts), "notified": 0}

    items = _digest_items_from_matches(deps.repo.unnotified_matches(DIGEST_MIN_SCORE))
    text = format_digest([i for _, i in items], day=day, **counts)
    if deps.send_telegram is None:
        logger.warning("Telegram not configured; digest not sent")
        return {"digest": text, "notified": 0}
    deps.send_telegram(text)
    deps.repo.mark_notified([match_id for match_id, _ in items])
    logger.info("Sent digest with %d matches", len(items))
    return {"digest": text, "notified": len(items)}


@traced("finalize_run")
def finalize_run(state: PipelineState, deps: Deps) -> PipelineState:
    deleted = 0
    if not state.get("dry_run"):
        deleted = deps.repo.delete_stale_jobs(deps.now() - timedelta(days=RETENTION_DAYS))
        logger.info("Retention: deleted %d jobs older than %d days", deleted, RETENTION_DAYS)
    deps.repo.finish_run(
        state["run_id"],
        status="success",
        jobs_fetched=state.get("jobs_fetched", 0),
        jobs_new=len(state.get("new_job_ids", [])),
        jobs_reranked=state.get("reranked", 0),
        gemini_calls=deps.gemini.calls,
    )
    return {"deleted_old_jobs": deleted}
