"""Local sentence embeddings (no API quota): BAAI/bge-small-en-v1.5, 384 dimensions."""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from typing import Any

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIMENSIONS = 384
BATCH_SIZE = 32


@lru_cache(maxsize=1)
def _load_model() -> Any:
    # Imported lazily: torch + transformers take seconds to import and are only needed here.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, device="cpu")


def embed(texts: Sequence[str]) -> list[list[float]]:
    """Unit-length embeddings (so cosine similarity == dot product), one per text."""
    if not texts:
        return []
    vectors = _load_model().encode(
        list(texts),
        batch_size=BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return [[float(x) for x in row] for row in vectors]
