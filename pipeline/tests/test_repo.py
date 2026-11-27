from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, cast

from supabase import Client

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


def test_upsert_jobs_with_no_jobs_makes_no_calls() -> None:
    fake = FakeRpcClient(responses=[])
    assert repo.upsert_jobs([], client=cast(Client, fake)) == []
    assert fake.calls == []
