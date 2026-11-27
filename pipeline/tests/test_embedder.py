from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from jobradar.embed import embedder


class FakeModel:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def encode(self, texts: list[str], **kwargs: Any) -> np.ndarray:
        self.calls.append({"texts": texts, **kwargs})
        return np.ones((len(texts), embedder.DIMENSIONS), dtype=np.float32)


@pytest.fixture
def fake_model(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    model = FakeModel()
    monkeypatch.setattr(embedder, "_load_model", lambda: model)
    return model


def test_embed_uses_normalised_batches_of_32(fake_model: FakeModel) -> None:
    vectors = embedder.embed(["a", "b"])

    assert len(vectors) == 2 and len(vectors[0]) == 384
    assert all(isinstance(x, float) for x in vectors[0])
    call = fake_model.calls[0]
    assert call["batch_size"] == 32
    assert call["normalize_embeddings"] is True


def test_embed_empty_list_does_not_load_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom() -> Any:
        raise AssertionError("model should not load")

    monkeypatch.setattr(embedder, "_load_model", boom)
    assert embedder.embed([]) == []


def test_model_name_is_bge_small() -> None:
    assert embedder.MODEL_NAME == "BAAI/bge-small-en-v1.5"
