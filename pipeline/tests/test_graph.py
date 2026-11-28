from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import BaseModel, SecretStr

from jobradar.companies_config import CompaniesConfig
from jobradar.config import Settings
from jobradar.graph.build import build_graph
from jobradar.graph.nodes import Deps, MissingProfileError
from jobradar.llm.gemini_client import GeminiOverloadedError, GeminiQuotaExhaustedError
from jobradar.llm.schemas import FitAssessment, JobRequirements
from jobradar.sources.models import Company, JobIn
from jobradar.sources.registry import SourceSettings

NOW = datetime(2026, 11, 28, 2, 30, tzinfo=UTC)

JOBS: dict[str, dict[str, Any]] = {
    "j1": {"title": "LLM Engineer", "location": "Chennai", "remote": False, "sim": 0.80},
    "j2": {"title": "AI Engineer", "location": "Remote - India", "remote": True, "sim": 0.70},
    "j3": {"title": "ML Engineer", "location": "Hyderabad", "remote": False, "sim": 0.66},
    "j4": {"title": "Director of AI", "location": "Chennai", "remote": False, "sim": 0.90},
    "j5": {"title": "Data Scientist", "location": "London", "remote": False, "sim": 0.95},
    # US-only remote: must be dropped by the remote rule even though it is the most similar.
    "j6": {"title": "Backend Engineer", "location": "New York City", "remote": True, "sim": 0.99},
}


def _settings() -> Settings:
    return Settings.model_construct(
        gemini_api_key=SecretStr("k"),
        gemini_fast_model="fast",
        gemini_smart_model="smart",
        gemini_call_delay_sec=0,
        max_normalize=40,
        max_rerank=20,
        vector_min_similarity=0.68,
        supabase_url="x",
        supabase_service_role_key=SecretStr("s"),
        telegram_bot_token=SecretStr("t"),
        telegram_chat_id="1",
    )


COMPANIES = CompaniesConfig(
    search_queries=["AI engineer"],
    locations=["Chennai"],
    exclude_title_keywords=["director"],
    allowed_locations=["chennai", "hyderabad"],
    remote_regions=["india", "worldwide"],
    aggregator_company_watchlist=[],
    companies=[],
)


@dataclass
class FakeRepo:
    new_ids: list[str] = field(default_factory=lambda: list(JOBS))
    profile: dict[str, Any] | None = field(
        default_factory=lambda: {
            "parsed": {"skills": ["Python"]},
            "embedding": "[1.0, 0.0]",
        }
    )
    normalized: dict[str, dict[str, Any]] = field(default_factory=dict)
    embeddings: dict[str, list[float]] = field(default_factory=dict)
    matches: dict[str, dict[str, Any]] = field(default_factory=dict)
    notified: list[str] = field(default_factory=list)
    finished: dict[str, Any] = field(default_factory=dict)
    deleted_before: datetime | None = None
    backfill_ids: list[str] = field(default_factory=list)
    unmatched_calls: list[datetime] = field(default_factory=list)
    unscored_ids: list[str] = field(default_factory=list)
    unscored_calls: list[datetime] = field(default_factory=list)

    def get_active_companies(self) -> list[Company]:
        return []

    def known_postings(self, source: str) -> frozenset[tuple[str, str]]:
        return frozenset()

    def upsert_jobs(self, jobs: Sequence[JobIn]) -> list[str]:
        return self.new_ids

    def get_jobs(self, ids: Sequence[str], columns: str = "*") -> list[dict[str, Any]]:
        out = []
        for i in ids:
            j = JOBS[i]
            out.append(
                {
                    "id": i,
                    "title": j["title"],
                    "location": j["location"],
                    "remote": j["remote"],
                    "company_name": "Acme",
                    "description_text": "Build LLM apps.",
                    "url": f"https://x/{i}",
                    "source": "greenhouse",
                    "is_watchlist": i == "j2",
                    "normalized": self.normalized.get(i),
                }
            )
        return out

    def set_job_embeddings(self, embeddings: dict[str, list[float]]) -> None:
        self.embeddings.update(embeddings)

    def unmatched_job_ids(self, since: datetime) -> list[str]:
        self.unmatched_calls.append(since)
        return [i for i in self.backfill_ids if i not in self.matches]

    def unscored_match_job_ids(self, since: datetime) -> list[str]:
        self.unscored_calls.append(since)
        return [i for i in self.unscored_ids if self.matches.get(i, {}).get("llm_score") is None]

    def get_profile(self) -> dict[str, Any] | None:
        return self.profile

    def set_job_normalized(self, job_id: str, normalized: dict[str, Any]) -> None:
        self.normalized[job_id] = normalized

    def save_match(self, **row: Any) -> dict[str, Any]:
        self.matches[row["job_id"]] = row
        return dict(row)

    def unnotified_matches(self, min_llm_score: int, limit: int = 200) -> list[dict[str, Any]]:
        rows = []
        for job_id, m in self.matches.items():
            if (m["llm_score"] or 0) >= min_llm_score and job_id not in self.notified:
                job = self.get_jobs([job_id])[0]
                rows.append(
                    {
                        "id": job_id,
                        "llm_score": m["llm_score"],
                        "vector_score": m["vector_score"],
                        "reasons": m["reasons"],
                        "jobs": {
                            k: job[k]
                            for k in ("title", "company_name", "location", "url", "source")
                        }
                        | {"is_watchlist": job["is_watchlist"]},
                    }
                )
        return rows

    def mark_notified(self, match_ids: Sequence[str]) -> None:
        self.notified += list(match_ids)

    def delete_stale_jobs(self, cutoff: datetime) -> int:
        self.deleted_before = cutoff
        return 7

    def finish_run(self, run_id: str, **kwargs: Any) -> None:
        self.finished = {"run_id": run_id, **kwargs}


class FakeGemini:
    fast_model = "fast"
    smart_model = "smart"

    def __init__(
        self, fail_rerank_after: int | None = None, failure: type[Exception] | None = None
    ) -> None:
        self.calls = 0
        self.prompts: list[tuple[str, str]] = []
        self.fail_rerank_after = fail_rerank_after
        self.failure = failure or GeminiQuotaExhaustedError
        self.reranks = 0

    def structured(self, prompt: str, schema: type[BaseModel], *, model: str) -> Any:
        self.calls += 1
        self.prompts.append((model, prompt))
        if schema is JobRequirements:
            return JobRequirements(
                must_have=["Python"],
                nice_to_have=[],
                min_years=2,
                seniority="mid",
                location_type="onsite",
                domain="AI",
            )
        if self.fail_rerank_after is not None and self.reranks >= self.fail_rerank_after:
            raise self.failure("gemini unavailable")
        self.reranks += 1
        return FitAssessment(
            llm_score=82,
            verdict="strong",
            matched_skills=["Python"],
            missing_skills=["AWS"],
            summary="Good fit.",
        )


def _deps(repo: FakeRepo, gemini: FakeGemini, sent: list[str]) -> Deps:
    def fetch_jobs(companies: list[Company], settings: SourceSettings) -> list[JobIn]:
        return [
            JobIn(source="lever", external_id=str(i), company_name="A", title="t", url="u")
            for i in range(5)
        ]

    return Deps(
        settings=_settings(),
        companies=COMPANIES,
        repo=repo,
        gemini=gemini,
        embed=fake_embed,
        fetch_jobs=fetch_jobs,
        send_telegram=sent.append,
        now=lambda: NOW,
    )


def fake_embed(texts: Sequence[str]) -> list[list[float]]:
    """Unit vectors whose cosine with the profile [1, 0] equals each job's ``sim``."""
    sims = {j["title"]: j["sim"] for j in JOBS.values()}
    out = []
    for text in texts:
        sim = sims[text.split("\n", 1)[0]]
        out.append([sim, math.sqrt(1 - sim * sim)])
    return out


def _run(
    deps: Deps, dry_run: bool = False, backfill_since: datetime | None = None
) -> dict[str, Any]:
    inputs: dict[str, Any] = {"run_id": "run-1", "dry_run": dry_run, "started_at": NOW.isoformat()}
    if backfill_since:
        inputs["backfill_since"] = backfill_since.isoformat()
    state: dict[str, Any] = build_graph(deps).invoke(inputs)
    return state


def test_full_run_filters_ranks_notifies_and_finalizes() -> None:
    repo, gemini = FakeRepo(), FakeGemini()
    sent: list[str] = []
    state = _run(_deps(repo, gemini, sent))

    # Rule filter: j4 (director), j5 (London, onsite), j6 (US-only remote) dropped;
    # j2 kept: remote and open to India.
    assert set(repo.embeddings) == {"j1", "j2", "j3"}
    # Vector filter: j3 (0.66) is just below the 0.68 threshold; scores are exact cosines.
    assert set(state["vector_scores"]) == {"j1", "j2"}
    assert state["vector_scores"]["j1"] == pytest.approx(0.80)
    assert repo.unmatched_calls == []  # not a backfill
    # Normalised with the fast model, ranked with the smart model; prompt_version stored.
    assert set(repo.normalized) == {"j1", "j2"}
    assert repo.normalized["j1"]["prompt_version"] == "normalize_job.v1"
    assert [m for m, _ in gemini.prompts] == ["fast", "fast", "smart", "smart"]
    assert repo.matches["j1"]["llm_score"] == 82
    assert repo.matches["j1"]["prompt_version"] == "rerank.v1"
    assert repo.matches["j1"]["reasons"] == {
        "matched_skills": ["Python"],
        "missing_skills": ["AWS"],
        "summary": "Good fit.",
    }
    assert repo.matches["j1"]["vector_score"] == pytest.approx(0.80)
    # Digest sent (highest final score first; watchlist starred) and marked notified.
    assert len(sent) == 1 and "LLM Engineer" in sent[0] and "⭐" in sent[0]
    assert sent[0].index("LLM Engineer") < sent[0].index("AI Engineer")
    assert set(repo.notified) == {"j1", "j2"}
    # Finalize: 60-day retention and run counters.
    assert repo.deleted_before == NOW - timedelta(days=60)
    assert repo.finished == {
        "run_id": "run-1",
        "status": "success",
        "jobs_fetched": 5,
        "jobs_new": 6,
        "jobs_reranked": 2,
        "gemini_calls": 4,
    }


def test_quiet_day_skips_ranking_but_still_sends_a_short_message() -> None:
    repo, gemini = FakeRepo(new_ids=[]), FakeGemini()
    sent: list[str] = []
    _run(_deps(repo, gemini, sent))
    assert gemini.calls == 0 and repo.embeddings == {}
    assert len(sent) == 1
    assert "No new jobs today" in sent[0] and "5 checked" in sent[0]
    assert repo.finished["status"] == "success" and repo.finished["jobs_new"] == 0


def test_quota_exhaustion_saves_remaining_matches_without_llm_score() -> None:
    repo, gemini = FakeRepo(), FakeGemini(fail_rerank_after=1)
    sent: list[str] = []
    _run(_deps(repo, gemini, sent))

    assert repo.matches["j1"]["llm_score"] == 82
    assert repo.matches["j2"]["llm_score"] is None
    assert repo.matches["j2"]["prompt_version"] is None
    assert repo.finished["status"] == "success"
    assert repo.finished["jobs_reranked"] == 1


def test_dry_run_writes_no_matches_sends_nothing_and_keeps_old_jobs() -> None:
    repo, gemini = FakeRepo(), FakeGemini()
    sent: list[str] = []
    state = _run(_deps(repo, gemini, sent), dry_run=True)

    assert repo.matches == {} and sent == [] and repo.notified == []
    assert repo.deleted_before is None
    assert "LLM Engineer" in state["digest"]


def test_cached_normalization_with_same_prompt_version_is_reused() -> None:
    repo, gemini = FakeRepo(), FakeGemini()
    sent: list[str] = []
    repo.normalized["j1"] = {
        "must_have": ["Go"],
        "nice_to_have": [],
        "min_years": None,
        "seniority": "mid",
        "location_type": "remote",
        "domain": "x",
        "prompt_version": "normalize_job.v1",
    }
    _run(_deps(repo, gemini, sent))
    fast_calls = [m for m, _ in gemini.prompts if m == "fast"]
    assert len(fast_calls) == 1  # only j2 was normalised
    assert repo.normalized["j1"]["must_have"] == ["Go"]


def test_backfill_ranks_stored_unmatched_jobs_even_without_new_jobs() -> None:
    repo, gemini = FakeRepo(new_ids=[], backfill_ids=["j1", "j2", "j4"]), FakeGemini()
    sent: list[str] = []
    since = NOW - timedelta(days=7)

    _run(_deps(repo, gemini, sent), backfill_since=since)

    assert repo.unmatched_calls == [since]
    assert set(repo.matches) == {"j1", "j2"}  # j4 still fails the rule filter
    assert len(sent) == 1 and "LLM Engineer" in sent[0]
    assert repo.finished["jobs_new"] == 0 and repo.finished["jobs_reranked"] == 2


def test_top_k_cap_keeps_the_most_similar_jobs() -> None:
    repo, gemini = FakeRepo(), FakeGemini()
    sent: list[str] = []
    deps = _deps(repo, gemini, sent)
    deps.settings = deps.settings.model_copy(update={"max_normalize": 1})
    state = _run(deps)
    assert set(state["vector_scores"]) == {"j1"}


def test_missing_profile_fails_with_a_clear_error() -> None:
    repo, gemini = FakeRepo(profile=None), FakeGemini()
    sent: list[str] = []
    with pytest.raises(MissingProfileError, match="upload_resume"):
        _run(_deps(repo, gemini, sent))


def test_overloaded_model_stops_rerank_and_saves_the_rest_unscored() -> None:
    repo, gemini = FakeRepo(), FakeGemini(fail_rerank_after=1, failure=GeminiOverloadedError)
    sent: list[str] = []
    _run(_deps(repo, gemini, sent))

    assert repo.matches["j1"]["llm_score"] == 82
    assert repo.matches["j2"]["llm_score"] is None
    assert repo.finished["status"] == "success"


def test_unscored_matches_from_the_last_week_are_retried_even_without_new_jobs() -> None:
    repo, gemini = FakeRepo(new_ids=[], unscored_ids=["j1", "j2"]), FakeGemini()
    repo.matches["j1"] = {"job_id": "j1", "llm_score": None, "vector_score": 0.8, "reasons": None}
    repo.matches["j2"] = {"job_id": "j2", "llm_score": None, "vector_score": 0.7, "reasons": None}
    sent: list[str] = []

    _run(_deps(repo, gemini, sent))

    assert repo.unscored_calls == [NOW - timedelta(days=7)]
    assert repo.matches["j1"]["llm_score"] == 82 and repo.matches["j2"]["llm_score"] == 82
    assert len(sent) == 1 and "LLM Engineer" in sent[0]
    assert repo.finished["jobs_new"] == 0 and repo.finished["jobs_reranked"] == 2


def test_nothing_new_and_nothing_unscored_skips_ranking() -> None:
    repo, gemini = FakeRepo(new_ids=[], unscored_ids=[]), FakeGemini()
    sent: list[str] = []
    _run(_deps(repo, gemini, sent))
    assert gemini.calls == 0 and len(sent) == 1 and "No new jobs today" in sent[0]
    assert repo.unscored_calls == [NOW - timedelta(days=7)]


def test_quiet_day_still_delivers_older_unsent_strong_matches() -> None:
    repo, gemini = FakeRepo(new_ids=[]), FakeGemini()
    repo.matches["j1"] = {
        "job_id": "j1",
        "llm_score": 80,
        "vector_score": 0.8,
        "reasons": {"summary": "Good", "missing_skills": []},
    }
    sent: list[str] = []
    _run(_deps(repo, gemini, sent))
    assert len(sent) == 1 and "LLM Engineer" in sent[0]
    assert repo.notified == ["j1"]
