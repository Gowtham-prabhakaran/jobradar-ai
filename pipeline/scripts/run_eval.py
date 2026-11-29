"""Measure ranking quality against the owner's own ratings (``eval_labels``).

Rate jobs on the dashboard ("Rate this job (0-100)" on a match page). Once at least 50 are rated,
this prints Spearman correlation and precision@10 for vector-only, Gemini-only and final rankings.
It makes no Gemini calls: it reuses the scores the pipeline already stored.

Usage (from /pipeline):
    uv run python scripts/run_eval.py                 # print the table
    uv run python scripts/run_eval.py --write-readme  # also update the README results block
    uv run python scripts/run_eval.py --langfuse      # also publish a Langfuse dataset run
    uv run python scripts/run_eval.py --min-labels 10 # preview with fewer labels (not for README)
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from jobradar.config import get_settings
from jobradar.db.supabase_client import get_supabase
from jobradar.evaluation import (
    MIN_LABELS,
    EvalRow,
    RankingMetrics,
    evaluate,
    replace_readme_block,
    results_table,
)

README = Path(__file__).resolve().parents[2] / "README.md"
DATASET = "jobradar-eval"


def load_rows() -> list[EvalRow]:
    db = get_supabase()
    labels = cast(
        list[dict[str, Any]],
        db.table("eval_labels").select("job_id, human_score").execute().data or [],
    )
    by_job = {str(r["job_id"]): int(r["human_score"]) for r in labels}
    rows: list[EvalRow] = []
    ids = list(by_job)
    for start in range(0, len(ids), 100):
        chunk = ids[start : start + 100]
        matches = cast(
            list[dict[str, Any]],
            db.table("matches")
            .select("job_id, vector_score, llm_score")
            .in_("job_id", chunk)
            .execute()
            .data
            or [],
        )
        for m in matches:
            rows.append(
                EvalRow(
                    job_id=str(m["job_id"]),
                    human_score=by_job[str(m["job_id"])],
                    vector_score=float(m["vector_score"]),
                    llm_score=None if m["llm_score"] is None else int(m["llm_score"]),
                )
            )
    return rows


def publish_to_langfuse(rows: Sequence[EvalRow], metrics: Sequence[RankingMetrics]) -> str | None:
    """Upload the labelled jobs as a Langfuse dataset and record this run's scores on it."""
    settings = get_settings()
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        print("Langfuse keys are not set; skipping --langfuse.", file=sys.stderr)
        return None
    from langfuse import Langfuse
    from langfuse.experiment import Evaluation

    client = Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key.get_secret_value(),
        host=settings.langfuse_host,
    )
    client.create_dataset(name=DATASET, description="Jobs the owner rated 0-100 on the dashboard")
    for r in rows:  # stable item ids, so re-running updates instead of duplicating
        client.create_dataset_item(
            dataset_name=DATASET,
            id=r.job_id,
            input={"job_id": r.job_id},
            expected_output={"human_score": r.human_score},
        )
    stored = {r.job_id: r for r in rows}

    def task(*, item: Any, **_: Any) -> dict[str, Any]:
        # No model call: the pipeline's stored scores are what is being evaluated.
        r = stored[item.input["job_id"]]
        return {"llm_score": r.llm_score, "vector_score": r.vector_score, "final": r.final}

    def abs_error(*, output: dict[str, Any], expected_output: Any, **_: Any) -> Evaluation:
        human = expected_output["human_score"]
        value = abs(output["final"] - human)
        return Evaluation(name="final_abs_error", value=value)

    def run_metrics(**_: Any) -> list[Evaluation]:
        out: list[Evaluation] = []
        for m in metrics:
            if m.spearman is not None:
                out.append(Evaluation(name=f"{m.name}_spearman", value=m.spearman))
            if m.precision_at_k is not None:
                out.append(Evaluation(name=f"{m.name}_precision_at_10", value=m.precision_at_k))
        return out

    dataset = client.get_dataset(DATASET)
    result = client.run_experiment(
        name="ranking-eval",
        run_name=f"ranking-eval {datetime.now(UTC):%Y-%m-%d %H:%M}",
        data=[i for i in dataset.items if i.id in stored],
        task=task,
        evaluators=[abs_error],
        run_evaluators=[run_metrics],
        max_concurrency=4,
    )
    client.flush()
    return result.dataset_run_url


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--min-labels", type=int, default=MIN_LABELS)
    parser.add_argument("--write-readme", action="store_true")
    parser.add_argument("--langfuse", action="store_true")
    args = parser.parse_args()

    rows = load_rows()
    if len(rows) < args.min_labels:
        print(
            f"Only {len(rows)} rated jobs; need {args.min_labels}. "
            "Rate more on the dashboard (match page, 'Rate this job').",
            file=sys.stderr,
        )
        return 1
    if args.write_readme and args.min_labels < MIN_LABELS:
        print(f"--write-readme needs at least {MIN_LABELS} labels.", file=sys.stderr)
        return 1

    metrics = evaluate(rows)
    table = results_table(metrics, labelled=len(rows), day=datetime.now(UTC).date().isoformat())
    print(table)

    if args.write_readme:
        README.write_text(
            replace_readme_block(README.read_text(encoding="utf-8"), table), encoding="utf-8"
        )
        print(f"\nUpdated {README.name}.")
    if args.langfuse:
        url = publish_to_langfuse(rows, metrics)
        if url:
            print(f"Langfuse dataset run: {url}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
