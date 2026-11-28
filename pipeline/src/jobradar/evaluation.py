"""Ranking evaluation (Phase 6): compare the owner's 0-100 ratings with the pipeline's scores.

Pure functions only, so they are easy to test; ``scripts/run_eval.py`` loads the data, prints the
table and optionally publishes it to the README and Langfuse.

Three rankings are compared against ``human_score``:

* ``vector``: cosine similarity alone (what the pipeline would do without Gemini),
* ``llm``: Gemini's re-rank score alone (only jobs Gemini scored),
* ``final``: the blended score the dashboard sorts by (``scoring.final_score``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from jobradar.scoring import final_score

RELEVANT_SCORE = 70  # a job the owner rates >= 70 counts as relevant for precision@k
TOP_K = 10
MIN_LABELS = 50


@dataclass(frozen=True)
class EvalRow:
    job_id: str
    human_score: int
    vector_score: float
    llm_score: int | None

    @property
    def final(self) -> float:
        return final_score(self.llm_score, self.vector_score)


@dataclass(frozen=True)
class RankingMetrics:
    name: str
    n: int
    spearman: float | None
    precision_at_k: float | None


def average_ranks(values: Sequence[float]) -> list[float]:
    """1-based ranks; tied values share the mean of the ranks they span."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        shared = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = shared
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Spearman's rho (Pearson on average ranks, so ties are handled). None if undefined."""
    if len(xs) != len(ys):
        raise ValueError("xs and ys must have the same length")
    if len(xs) < 3:
        return None
    rx, ry = average_ranks(xs), average_ranks(ys)
    n = len(rx)
    mx, my = sum(rx) / n, sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx == 0 or vy == 0:
        return None
    return float(cov / (vx * vy) ** 0.5)


def precision_at_k(
    rows: Sequence[EvalRow],
    key: Callable[[EvalRow], float],
    k: int = TOP_K,
    relevant: int = RELEVANT_SCORE,
) -> float | None:
    """Share of the top-k rows (by ``key``, highest first) that the owner rated >= ``relevant``.

    Ties are broken by job id so the result is deterministic. None when there are no rows.
    """
    if not rows:
        return None
    top = sorted(rows, key=lambda r: (-key(r), r.job_id))[:k]
    return sum(1 for r in top if r.human_score >= relevant) / len(top)


def evaluate(rows: Sequence[EvalRow], k: int = TOP_K) -> list[RankingMetrics]:
    scored = [r for r in rows if r.llm_score is not None]
    rankings: list[tuple[str, Sequence[EvalRow], Callable[[EvalRow], float]]] = [
        ("vector", rows, lambda r: r.vector_score),
        ("llm", scored, lambda r: float(r.llm_score or 0)),
        ("final", rows, lambda r: r.final),
    ]
    return [
        RankingMetrics(
            name=name,
            n=len(subset),
            spearman=spearman([key(r) for r in subset], [r.human_score for r in subset]),
            precision_at_k=precision_at_k(subset, key, k),
        )
        for name, subset, key in rankings
    ]


LABELS = {
    "vector": "Vector only (cosine similarity)",
    "llm": "Gemini re-rank score only",
    "final": "Final score (0.7 x Gemini + 30 x vector)",
}


def _fmt(value: float | None, digits: int = 2) -> str:
    return "n/a" if value is None else f"{value:.{digits}f}"


def results_table(
    metrics: Sequence[RankingMetrics], labelled: int, day: str, k: int = TOP_K
) -> str:
    """Markdown table for the README."""
    lines = [
        f"Evaluated on {day} against {labelled} jobs rated by the owner "
        f"(relevant = rated {RELEVANT_SCORE} or more).",
        "",
        f"| Ranking | Jobs | Spearman (rho) vs owner | Precision@{k} |",
        "| --- | ---: | ---: | ---: |",
    ]
    for m in metrics:
        lines.append(
            f"| {LABELS.get(m.name, m.name)} | {m.n} | {_fmt(m.spearman)} "
            f"| {_fmt(m.precision_at_k)} |"
        )
    return "\n".join(lines)


README_START = "<!-- eval:start -->"
README_END = "<!-- eval:end -->"


def replace_readme_block(readme: str, table: str) -> str:
    """Put ``table`` between the eval markers; raise if the markers are missing."""
    start, end = readme.find(README_START), readme.find(README_END)
    if start == -1 or end == -1 or end < start:
        raise ValueError(f"README needs {README_START} and {README_END} markers")
    return readme[: start + len(README_START)] + "\n" + table + "\n" + readme[end:]
