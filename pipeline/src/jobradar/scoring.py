"""Ranking helpers shared by the pipeline (and mirrored by the dashboard)."""

from __future__ import annotations

import json
from typing import Any

LLM_WEIGHT = 0.7
VECTOR_WEIGHT = 30.0


def final_score(llm_score: int | None, vector_score: float) -> float:
    """``0.7 * llm_score + 30 * vector_score``; without an LLM score only the vector part counts."""
    return LLM_WEIGHT * (llm_score or 0) + VECTOR_WEIGHT * vector_score


def parse_vector(value: Any) -> list[float]:
    """pgvector columns arrive from PostgREST as a string like ``"[0.1,0.2]"``."""
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, list):
        raise ValueError("expected a vector")
    return [float(x) for x in value]
