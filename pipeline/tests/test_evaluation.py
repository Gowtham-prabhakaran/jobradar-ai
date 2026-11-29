from __future__ import annotations

import pytest

from jobradar.evaluation import (
    README_END,
    README_START,
    EvalRow,
    average_ranks,
    evaluate,
    precision_at_k,
    replace_readme_block,
    results_table,
    spearman,
)


def row(i: int, human: int, vector: float, llm: int | None) -> EvalRow:
    return EvalRow(job_id=f"job-{i:02d}", human_score=human, vector_score=vector, llm_score=llm)


def test_average_ranks_share_ties() -> None:
    assert average_ranks([10, 20, 20, 5]) == [2.0, 3.5, 3.5, 1.0]


def test_spearman_perfect_and_inverse() -> None:
    assert spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman([1, 2, 3, 4], [40, 30, 20, 10]) == pytest.approx(-1.0)


def test_spearman_matches_known_value_with_ties() -> None:
    # scipy.stats.spearmanr([1, 2, 2, 3, 5], [2, 1, 4, 3, 5]).statistic == 0.6668859288553503
    assert spearman([1, 2, 2, 3, 5], [2, 1, 4, 3, 5]) == pytest.approx(0.6668859288553503)


def test_spearman_is_undefined_for_tiny_or_constant_input() -> None:
    assert spearman([1, 2], [1, 2]) is None
    assert spearman([5, 5, 5], [1, 2, 3]) is None
    with pytest.raises(ValueError):
        spearman([1, 2, 3], [1, 2])


def test_precision_at_k_counts_relevant_jobs_in_the_top_k() -> None:
    rows = [row(i, human=80 if i < 3 else 20, vector=1 - i / 100, llm=None) for i in range(12)]
    assert precision_at_k(rows, lambda r: r.vector_score, k=10) == pytest.approx(0.3)
    assert precision_at_k(rows, lambda r: -r.vector_score, k=10) == pytest.approx(0.1)
    assert precision_at_k([], lambda r: r.vector_score) is None


def test_precision_at_k_uses_all_rows_when_fewer_than_k() -> None:
    rows = [row(0, 90, 0.9, None), row(1, 10, 0.8, None)]
    assert precision_at_k(rows, lambda r: r.vector_score, k=10) == pytest.approx(0.5)


def test_evaluate_compares_vector_llm_and_final_rankings() -> None:
    rows = [
        row(0, human=90, vector=0.70, llm=95),
        row(1, human=75, vector=0.80, llm=80),
        row(2, human=40, vector=0.90, llm=35),
        row(3, human=10, vector=0.85, llm=5),
        row(4, human=60, vector=0.75, llm=None),
    ]
    metrics = {m.name: m for m in evaluate(rows, k=2)}
    assert metrics["vector"].n == 5
    assert metrics["llm"].n == 4  # the unscored job is left out of the LLM-only ranking
    assert metrics["llm"].spearman == pytest.approx(1.0)
    assert metrics["llm"].precision_at_k == pytest.approx(1.0)
    assert metrics["vector"].precision_at_k == pytest.approx(0.0)
    assert metrics["final"].spearman is not None
    assert metrics["final"].spearman > metrics["vector"].spearman  # type: ignore[operator]


def test_results_table_and_readme_block() -> None:
    metrics = evaluate([row(0, 90, 0.7, 95), row(1, 20, 0.8, 10), row(2, 50, 0.6, None)])
    table = results_table(metrics, labelled=3, day="2026-11-28")
    assert "| Ranking | Jobs | Spearman (rho) vs owner | Precision@10 |" in table
    assert "against 3 jobs" in table
    assert "n/a" in table  # 2 scored jobs is too few for a correlation

    readme = f"# X\n\n{README_START}\nold\n{README_END}\nafter\n"
    updated = replace_readme_block(readme, table)
    assert "old" not in updated
    assert table in updated and updated.endswith(f"{README_END}\nafter\n")
    with pytest.raises(ValueError):
        replace_readme_block("# no markers", table)
