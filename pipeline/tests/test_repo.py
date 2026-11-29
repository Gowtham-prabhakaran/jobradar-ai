from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, cast

import httpx
from supabase import Client
from tenacity import wait_none

from jobradar.db import repo
from jobradar.sources.models import JobIn


@dataclass
class _Result:
    data: Any


@dataclass
class _Call:
    result: _Result

    def execute(self) -> _Result:
        return self.result


@dataclass
class FakeRpcClient:
    """Records rpc() calls; returns a configured list of new ids per call."""

    responses: list[list[str]]
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def rpc(self, name: str, params: dict[str, Any]) -> _Call:
        self.calls.append((name, params))
        return _Call(_Result(self.responses[len(self.calls) - 1]))


def _job(i: int) -> JobIn:
    return JobIn(
        source="lever",
        external_id=str(i),
        company_name="Acme",
        title=f"Engineer {i}",
        url=f"https://example.com/{i}",
    )


def test_upsert_jobs_batches_and_returns_only_new_ids(monkeypatch: Any) -> None:
    monkeypatch.setattr(repo, "INSERT_BATCH_SIZE", 2)
    fake = FakeRpcClient(responses=[["id-0"], [], ["id-4"]])

    new_ids = repo.upsert_jobs([_job(i) for i in range(5)], client=cast(Client, fake))

    assert new_ids == ["id-0", "id-4"]
    assert [name for name, _ in fake.calls] == ["insert_new_jobs"] * 3
    assert [len(p["new_jobs"]) for _, p in fake.calls] == [2, 2, 1]
    first = fake.calls[0][1]["new_jobs"][0]
    assert first["dedupe_hash"] == _job(0).dedupe_hash
    assert first["external_id"] == "0"
    assert first["posted_at"] is None


@dataclass
class FakeTableClient:
    """Serves ``rows`` through table().select().eq().range().execute(), honouring the range."""

    rows: list[dict[str, Any]]
    ranges: list[tuple[int, int]] = field(default_factory=list)
    filters: list[tuple[str, str]] = field(default_factory=list)

    def table(self, _name: str) -> FakeTableClient:
        return self

    def select(self, _cols: str) -> FakeTableClient:
        return self

    def eq(self, col: str, value: str) -> FakeTableClient:
        self.filters.append((col, value))
        return self

    def range(self, start: int, end: int) -> _Call:
        self.ranges.append((start, end))
        return _Call(_Result(self.rows[start : end + 1]))


def test_known_postings_pages_through_all_rows(monkeypatch: Any) -> None:
    monkeypatch.setattr(repo, "SELECT_PAGE_SIZE", 2)
    fake = FakeTableClient(rows=[{"external_id": f"/job/{i}", "title": f"T{i}"} for i in range(5)])

    postings = repo.known_postings("workday", client=cast(Client, fake))

    assert postings == frozenset((f"/job/{i}", f"T{i}") for i in range(5))
    assert fake.ranges == [(0, 1), (2, 3), (4, 5)]
    assert fake.filters[0] == ("source", "workday")


class FakeUpdateClient:
    """table().update().eq().execute(); can fail the first N executes with a transport error."""

    def __init__(self, log: list[tuple[int, str]], fail_first: int = 0) -> None:
        self.log = log
        self.fail_first = fail_first
        self._job_id = ""

    def table(self, _name: str) -> FakeUpdateClient:
        return self

    def update(self, _row: dict[str, Any]) -> FakeUpdateClient:
        return self

    def eq(self, _col: str, value: str) -> FakeUpdateClient:
        self._job_id = value
        return self

    def execute(self) -> _Result:
        if self.fail_first > 0:
            self.fail_first -= 1
            raise httpx.RemoteProtocolError("Server disconnected")
        self.log.append((id(self), self._job_id))
        return _Result([])


def test_set_job_embeddings_uses_one_client_per_thread_and_retries_disconnects(
    monkeypatch: Any,
) -> None:
    monkeypatch.setattr(repo, "_wait_transient", wait_none())
    log: list[tuple[int, str]] = []
    created: list[FakeUpdateClient] = []
    lock = threading.Lock()

    def factory() -> Client:
        with lock:
            fake = FakeUpdateClient(log, fail_first=1 if not created else 0)
            created.append(fake)
        return cast(Client, fake)

    embeddings = {f"job-{i}": [0.1, 0.2] for i in range(40)}
    repo.set_job_embeddings(embeddings, client_factory=factory)

    assert sorted(job_id for _, job_id in log) == sorted(embeddings)  # every job written once
    assert 1 <= len(created) <= repo.EMBEDDING_WRITERS  # clients are per thread, not per row
    assert len({client_id for client_id, _ in log}) == len(created)


def test_upsert_jobs_with_no_jobs_makes_no_calls() -> None:
    fake = FakeRpcClient(responses=[])
    assert repo.upsert_jobs([], client=cast(Client, fake)) == []
    assert fake.calls == []


class FakeFlakyTable:
    """Any chain of table().update/upsert/eq/in_() calls; the first N executes disconnect."""

    def __init__(self, fail_first: int, data: Any = None) -> None:
        self.fail_first = fail_first
        self.executes = 0
        self.data = data if data is not None else [{"id": "m1"}]

    def __getattr__(self, _name: str) -> Any:
        return lambda *_a, **_k: self

    def execute(self) -> _Result:
        self.executes += 1
        if self.fail_first > 0:
            self.fail_first -= 1
            raise httpx.RemoteProtocolError("Server disconnected")
        return _Result(self.data)


def test_writes_during_slow_gemini_steps_retry_a_dropped_connection(monkeypatch: Any) -> None:
    # The Supabase connection can go idle (and be closed) while the pipeline waits between
    # Gemini calls; the next write must reconnect instead of failing the run.
    monkeypatch.setattr(repo, "_wait_transient", wait_none())

    normalized = FakeFlakyTable(fail_first=1)
    repo.set_job_normalized("job-1", {"skills": []}, client=cast(Client, normalized))
    assert normalized.executes == 2

    match = FakeFlakyTable(fail_first=2)
    row = repo.save_match(
        job_id="job-1", run_id="run-1", vector_score=0.8, client=cast(Client, match)
    )
    assert row == {"id": "m1"} and match.executes == 3

    run = FakeFlakyTable(fail_first=1)
    repo.finish_run("run-1", status="success", client=cast(Client, run))
    assert run.executes == 2
