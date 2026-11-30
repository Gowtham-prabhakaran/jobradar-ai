"""Repository layer: every database read/write the pipeline makes goes through here."""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any, Literal, cast

import httpx
from supabase import Client
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from jobradar.db.supabase_client import get_supabase, new_supabase
from jobradar.sources.models import Company, JobIn

# Keeps each RPC payload around 1-2 MB (descriptions are capped at 8,000 chars).
INSERT_BATCH_SIZE = 200
# Supabase's PostgREST returns at most 1,000 rows per request by default.
SELECT_PAGE_SIZE = 1000
# ids per `in.(...)` filter; keeps request URLs well under server limits.
ID_CHUNK = 150
# Concurrent single-row UPDATEs when storing embeddings (a backfill can embed ~1,500 jobs).
EMBEDDING_WRITERS = 8
_wait_transient = wait_exponential(multiplier=1, min=1, max=8)

RunStatus = Literal["running", "success", "failed"]


def _rows(data: Any) -> list[dict[str, Any]]:
    return cast(list[dict[str, Any]], data or [])


def _chunks[T](items: Sequence[T], size: int) -> Iterable[Sequence[T]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


# --- jobs --------------------------------------------------------------------------------------


def upsert_jobs(jobs: Sequence[JobIn], client: Client | None = None) -> list[str]:
    """Insert jobs, skipping any already stored; return ids of newly inserted jobs only.

    Uses the ``insert_new_jobs`` RPC, which skips rows that conflict on ``dedupe_hash`` or on
    ``(source, external_id)``, including duplicates within the same batch.
    """
    db = client or get_supabase()
    new_ids: list[str] = []
    for batch in _chunks(jobs, INSERT_BATCH_SIZE):
        payload = [job.model_dump(mode="json") for job in batch]
        response = db.rpc("insert_new_jobs", {"new_jobs": payload}).execute()
        new_ids.extend(str(job_id) for job_id in cast(list[Any], response.data or []))
    return new_ids


def known_postings(source: str, client: Client | None = None) -> frozenset[tuple[str, str]]:
    """``(external_id, title)`` of every stored job from ``source``.

    Paged, because PostgREST caps the rows returned per request.
    """
    db = client or get_supabase()
    postings: set[tuple[str, str]] = set()
    start = 0
    while True:
        response = (
            db.table("jobs")
            .select("external_id, title")
            .eq("source", source)
            .range(start, start + SELECT_PAGE_SIZE - 1)
            .execute()
        )
        rows = _rows(response.data)
        postings.update((str(r["external_id"]), str(r["title"])) for r in rows)
        if len(rows) < SELECT_PAGE_SIZE:
            return frozenset(postings)
        start += SELECT_PAGE_SIZE


def get_jobs(
    ids: Sequence[str], columns: str = "*", client: Client | None = None
) -> list[dict[str, Any]]:
    """Rows of ``jobs`` for ``ids`` (any order), selecting ``columns``."""
    db = client or get_supabase()
    rows: list[dict[str, Any]] = []
    for chunk in _chunks(list(ids), ID_CHUNK):
        rows += _rows(db.table("jobs").select(columns).in_("id", list(chunk)).execute().data)
    return rows


def _execute_with_retry(query: Any) -> Any:
    """``query.execute()``, retried on transport errors (a dropped connection is replaced)."""
    for attempt in Retrying(
        stop=stop_after_attempt(3),
        wait=_wait_transient,
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    ):
        with attempt:
            return query.execute()
    raise AssertionError("unreachable")


def set_job_embeddings(
    embeddings: dict[str, list[float]],
    client_factory: Callable[[], Client] = new_supabase,
) -> None:
    """Store embeddings for many jobs: one UPDATE per job, sent from worker threads.

    Each thread has its own client: sharing one HTTP/2 connection across threads drops requests
    ("Server disconnected"), which failed the first backfill.
    """
    local = threading.local()

    def update(item: tuple[str, list[float]]) -> None:
        if not hasattr(local, "db"):
            local.db = client_factory()
        job_id, vector = item
        _execute_with_retry(local.db.table("jobs").update({"embedding": vector}).eq("id", job_id))

    with ThreadPoolExecutor(max_workers=EMBEDDING_WRITERS) as pool:
        list(pool.map(update, embeddings.items()))


def unmatched_job_ids(since: datetime, client: Client | None = None) -> list[str]:
    """Jobs first seen at or after ``since`` that have no match yet (for --backfill-days)."""
    db = client or get_supabase()
    ids: list[str] = []
    start = 0
    while True:
        rows = _rows(
            db.table("jobs")
            .select("id")
            .gte("first_seen_at", since.isoformat())
            .order("first_seen_at")
            .range(start, start + SELECT_PAGE_SIZE - 1)
            .execute()
            .data
        )
        ids += [str(r["id"]) for r in rows]
        if len(rows) < SELECT_PAGE_SIZE:
            break
        start += SELECT_PAGE_SIZE
    matched: set[str] = set()
    for chunk in _chunks(ids, ID_CHUNK):
        rows = _rows(db.table("matches").select("job_id").in_("job_id", list(chunk)).execute().data)
        matched.update(str(r["job_id"]) for r in rows)
    return [i for i in ids if i not in matched]


def set_job_normalized(
    job_id: str, normalized: dict[str, Any], client: Client | None = None
) -> None:
    db = client or get_supabase()
    _execute_with_retry(db.table("jobs").update({"normalized": normalized}).eq("id", job_id))


def delete_stale_jobs(cutoff: datetime, client: Client | None = None) -> int:
    """Delete jobs first seen before ``cutoff`` that have no match and no eval label."""
    db = client or get_supabase()
    old_ids: list[str] = []
    start = 0
    while True:
        rows = _rows(
            db.table("jobs")
            .select("id")
            .lt("first_seen_at", cutoff.isoformat())
            .order("first_seen_at")
            .range(start, start + SELECT_PAGE_SIZE - 1)
            .execute()
            .data
        )
        old_ids += [str(r["id"]) for r in rows]
        if len(rows) < SELECT_PAGE_SIZE:
            break
        start += SELECT_PAGE_SIZE
    deleted = 0
    for chunk in _chunks(old_ids, ID_CHUNK):
        ids = list(chunk)
        keep = {
            str(r["job_id"])
            for table in ("matches", "eval_labels")
            for r in _rows(db.table(table).select("job_id").in_("job_id", ids).execute().data)
        }
        stale = [i for i in ids if i not in keep]
        if stale:
            db.table("jobs").delete().in_("id", stale).execute()
            deleted += len(stale)
    return deleted


def vector_candidates(
    embedding: Sequence[float], since: datetime, k: int, client: Client | None = None
) -> list[tuple[str, float]]:
    """Top-``k`` jobs first seen since ``since``, by cosine similarity to ``embedding``."""
    db = client or get_supabase()
    response = _execute_with_retry(
        db.rpc(
            "match_jobs",
            {"query_embedding": list(embedding), "since": since.isoformat(), "match_count": k},
        )
    )
    return [(str(r["job_id"]), float(r["similarity"])) for r in _rows(response.data)]


# --- profile -----------------------------------------------------------------------------------


def get_profile(client: Client | None = None) -> dict[str, Any] | None:
    db = client or get_supabase()
    rows = _rows(db.table("profile").select("*").limit(1).execute().data)
    return rows[0] if rows else None


def upsert_profile(
    *,
    raw_text_hash: str,
    parsed: dict[str, Any],
    summary_text: str,
    embedding: Sequence[float],
    prompt_version: str,
    resume_text: str,
    client: Client | None = None,
) -> dict[str, Any]:
    """``resume_text`` is the PII-stripped resume (the text Gemini saw), used for tailoring."""
    db = client or get_supabase()
    row = {
        "singleton": True,
        "raw_text_hash": raw_text_hash,
        "parsed": parsed,
        "summary_text": summary_text,
        "embedding": list(embedding),
        "prompt_version": prompt_version,
        "resume_text": resume_text,
        "updated_at": datetime.now(UTC).isoformat(),
        "embedded_at": datetime.now(UTC).isoformat(),
    }
    response = db.table("profile").upsert(row, on_conflict="singleton").execute()
    return _rows(response.data)[0]


def set_profile_resume_text(resume_text: str, client: Client | None = None) -> None:
    """Backfill the stripped resume text without re-parsing (no Gemini call)."""
    db = client or get_supabase()
    db.table("profile").update({"resume_text": resume_text}).eq("singleton", True).execute()


def set_profile_embedding(
    summary_text: str, embedding: Sequence[float], client: Client | None = None
) -> None:
    """Store a re-built summary and embedding (after the owner edited the profile)."""
    db = client or get_supabase()
    _execute_with_retry(
        db.table("profile")
        .update(
            {
                "summary_text": summary_text,
                "embedding": list(embedding),
                "embedded_at": datetime.now(UTC).isoformat(),
            }
        )
        .eq("singleton", True)
    )


# --- search settings ---------------------------------------------------------------------------


def get_search_settings(client: Client | None = None) -> dict[str, Any] | None:
    db = client or get_supabase()
    rows = _rows(_execute_with_retry(db.table("search_settings").select("*").limit(1)).data)
    return rows[0] if rows else None


def save_search_settings(
    values: dict[str, list[str]], *, overwrite: bool, client: Client | None = None
) -> bool:
    """Seed (or, with ``overwrite``, replace) the settings row. Returns True when written."""
    db = client or get_supabase()
    if not overwrite and get_search_settings(db) is not None:
        return False
    row = {"singleton": True, **values, "updated_at": datetime.now(UTC).isoformat()}
    _execute_with_retry(db.table("search_settings").upsert(row, on_conflict="singleton"))
    return True


# --- companies ---------------------------------------------------------------------------------


def get_active_companies(client: Client | None = None) -> list[Company]:
    db = client or get_supabase()
    response = (
        db.table("companies")
        .select("name, source, board_token, active")
        .eq("active", True)
        .order("name")
        .execute()
    )
    return [Company.model_validate(r) for r in _rows(response.data)]


def upsert_companies(
    companies: Sequence[Company], client: Client | None = None, *, add_only: bool = False
) -> int:
    """Write boards from companies.yaml. ``add_only`` inserts missing boards and leaves existing
    rows (and any on/off choice made in the dashboard) untouched."""
    db = client or get_supabase()
    if not companies:
        return 0
    rows = [c.model_dump() for c in companies]
    response = (
        db.table("companies")
        .upsert(rows, on_conflict="source,board_token", ignore_duplicates=add_only)
        .execute()
    )
    return len(_rows(response.data))


def deactivate_companies_not_in(companies: Sequence[Company], client: Client | None = None) -> int:
    """Mark boards that were removed from companies.yaml as inactive (history is kept)."""
    db = client or get_supabase()
    keep = {(c.source, c.board_token) for c in companies}
    stored = _rows(db.table("companies").select("id, source, board_token").execute().data)
    stale = [r["id"] for r in stored if (r["source"], r["board_token"]) not in keep]
    if stale:
        db.table("companies").update({"active": False}).in_("id", stale).execute()
    return len(stale)


# --- matches -----------------------------------------------------------------------------------


def save_match(
    *,
    job_id: str,
    run_id: str,
    vector_score: float,
    llm_score: int | None = None,
    verdict: str | None = None,
    reasons: dict[str, Any] | None = None,
    prompt_version: str | None = None,
    client: Client | None = None,
) -> dict[str, Any]:
    """Create or refresh the match for ``job_id``; owner-set fields (status) are left alone."""
    db = client or get_supabase()
    row = {
        "job_id": job_id,
        "run_id": run_id,
        "vector_score": vector_score,
        "llm_score": llm_score,
        "verdict": verdict,
        "reasons": reasons,
        "prompt_version": prompt_version,
    }
    response = _execute_with_retry(db.table("matches").upsert(row, on_conflict="job_id"))
    return _rows(response.data)[0]


def unscored_match_job_ids(since: datetime, client: Client | None = None) -> list[str]:
    """Job ids of matches created since ``since`` that still have no ``llm_score``."""
    db = client or get_supabase()
    response = (
        db.table("matches")
        .select("job_id")
        .is_("llm_score", "null")
        .gte("created_at", since.isoformat())
        .limit(SELECT_PAGE_SIZE)
    )
    response = _execute_with_retry(response)
    return [str(r["job_id"]) for r in _rows(response.data)]


def unnotified_matches(
    min_llm_score: int, limit: int = 200, client: Client | None = None
) -> list[dict[str, Any]]:
    """Matches not yet sent to Telegram with ``llm_score >= min_llm_score``, with their job."""
    db = client or get_supabase()
    response = (
        db.table("matches")
        .select(
            "id, llm_score, vector_score, reasons, "
            "jobs(title, company_name, location, url, source, is_watchlist)"
        )
        .eq("notified", False)
        .gte("llm_score", min_llm_score)
        .order("llm_score", desc=True)
        .limit(limit)
    )
    return _rows(_execute_with_retry(response).data)


def mark_notified(match_ids: Sequence[str], client: Client | None = None) -> None:
    if not match_ids:
        return
    db = client or get_supabase()
    _execute_with_retry(db.table("matches").update({"notified": True}).in_("id", list(match_ids)))


# --- runs --------------------------------------------------------------------------------------


def start_run(client: Client | None = None) -> str:
    db = client or get_supabase()
    response = db.table("runs").insert({"status": "running"}).execute()
    return str(_rows(response.data)[0]["id"])


def finish_run(
    run_id: str,
    *,
    status: RunStatus,
    jobs_fetched: int = 0,
    jobs_new: int = 0,
    jobs_reranked: int = 0,
    gemini_calls: int = 0,
    error: str | None = None,
    client: Client | None = None,
) -> None:
    db = client or get_supabase()
    query = (
        db.table("runs")
        .update(
            {
                "finished_at": datetime.now(UTC).isoformat(),
                "status": status,
                "jobs_fetched": jobs_fetched,
                "jobs_new": jobs_new,
                "jobs_reranked": jobs_reranked,
                "gemini_calls": gemini_calls,
                "error": error,
            }
        )
        .eq("id", run_id)
    )
    _execute_with_retry(query)
