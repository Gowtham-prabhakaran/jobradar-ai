"""State passed between LangGraph nodes. Each node returns only the keys it changes."""

from __future__ import annotations

from typing import Any, TypedDict

from jobradar.sources.models import JobIn


class PipelineState(TypedDict, total=False):
    # Inputs
    run_id: str
    dry_run: bool
    started_at: str  # ISO timestamp of the run start
    backfill_since: str  # ISO timestamp; also rank stored, unmatched jobs first seen since then
    # fetch / dedupe_store
    jobs: list[JobIn]
    jobs_fetched: int
    new_job_ids: list[str]
    retry_job_ids: list[str]  # unscored matches from recent runs, re-ranked again
    # rule_filter / embed_and_vector_filter / normalize
    candidate_ids: list[str]
    vector_scores: dict[str, float]
    normalized: dict[str, dict[str, Any]]
    # rerank / notify / finalize_run
    assessments: list[dict[str, Any]]
    reranked: int
    digest: str
    notified: int
    deleted_old_jobs: int
