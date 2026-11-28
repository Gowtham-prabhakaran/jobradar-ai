from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from google.genai import errors
from pydantic import BaseModel, Field, SecretStr

from jobradar.config import Settings
from jobradar.llm.gemini_client import (
    GeminiBudgetExceededError,
    GeminiClient,
    GeminiError,
    GeminiNotConfiguredError,
    GeminiOverloadedError,
    GeminiQuotaExhaustedError,
)


class Answer(BaseModel):
    score: int = Field(ge=0, le=100)
    note: str


@dataclass
class _Response:
    text: str


@dataclass
class FakeModels:
    """Plays back a script of responses/exceptions for generate_content."""

    script: list[Any]
    calls: list[dict[str, Any]] = field(default_factory=list)

    def generate_content(self, *, model: str, contents: Any, config: Any) -> _Response:
        self.calls.append({"model": model, "contents": contents, "config": config})
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return _Response(item)


@dataclass
class FakeGenai:
    models: FakeModels


def _settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "gemini_api_key": SecretStr("k"),
        "gemini_fast_model": "fast-model",
        "gemini_smart_model": "smart-model",
        "gemini_call_delay_sec": 4.0,
        "gemini_smart_call_delay_sec": 12.0,
        "supabase_url": "https://x.supabase.co",
        "supabase_service_role_key": SecretStr("s"),
    }
    base.update(overrides)
    return Settings.model_construct(**base)


def _quota_error() -> errors.ClientError:
    return errors.ClientError(
        429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}}
    )


def _client(script: list[Any], **kwargs: Any) -> tuple[GeminiClient, FakeModels, list[float]]:
    models = FakeModels(script)
    sleeps: list[float] = []
    kwargs.setdefault("clock", lambda: 0.0)  # frozen clock unless a test drives time itself
    client = GeminiClient(
        _settings(), genai_client=FakeGenai(models), sleep=sleeps.append, **kwargs
    )
    return client, models, sleeps


def test_structured_parses_json_into_schema_with_low_temperature() -> None:
    client, models, _ = _client(['{"score": 80, "note": "ok"}'])

    result = client.structured("prompt text", Answer, model=client.fast_model)

    assert result == Answer(score=80, note="ok")
    call = models.calls[0]
    assert call["model"] == "fast-model"
    assert call["contents"] == "prompt text"
    assert call["config"].response_mime_type == "application/json"
    assert call["config"].response_schema is Answer
    assert call["config"].temperature == 0.2
    assert client.calls == 1


def test_fast_model_calls_are_spaced_by_the_fast_delay() -> None:
    client, _, sleeps = _client(['{"score": 1, "note": "a"}', '{"score": 2, "note": "b"}'])
    client.structured("p", Answer, model=client.fast_model)
    client.structured("p", Answer, model=client.fast_model)
    assert sleeps == [4.0]  # no wait before the first call


def test_smart_model_calls_are_spaced_by_the_smart_delay() -> None:
    """Flash allows 5 requests/minute on the free tier (Flash-Lite 15), so it needs 12 s gaps."""
    client, _, sleeps = _client(['{"score": 1, "note": "a"}', '{"score": 2, "note": "b"}'])
    client.structured("p", Answer, model=client.smart_model)
    client.structured("p", Answer, model=client.smart_model)
    assert sleeps == [12.0]


def test_each_model_is_paced_independently() -> None:
    """Rate limits are per model: switching from fast to smart needs no wait."""
    client, _, sleeps = _client(['{"score": 1, "note": "a"}'] * 3)
    client.structured("p", Answer, model=client.fast_model)
    client.structured("p", Answer, model=client.smart_model)
    assert sleeps == []
    client.structured("p", Answer, model=client.fast_model)
    assert sleeps == [4.0]


def test_pacing_counts_from_the_previous_call_start() -> None:
    """A slow call already used up the gap, so the next one need not wait the full delay."""
    now = [100.0]
    client, models, sleeps = _client(['{"score": 1, "note": "a"}'] * 3, clock=lambda: now[0])
    client.structured("p", Answer, model=client.fast_model)  # starts at t=100
    now[0] = 110.0  # 10 s later: more than the 4 s gap
    client.structured("p", Answer, model=client.fast_model)
    now[0] = 111.5  # 1.5 s after the previous start
    client.structured("p", Answer, model=client.fast_model)
    assert sleeps == [pytest.approx(2.5)]
    assert len(models.calls) == 3


def test_timeouts_are_retried_then_succeed() -> None:
    client, models, _ = _client([TimeoutError("read timed out"), '{"score": 7, "note": "x"}'],
                                retry_wait=0)  # fmt: skip
    assert client.structured("p", Answer, model=client.fast_model).score == 7
    assert len(models.calls) == 2


def test_persistent_network_errors_become_gemini_error_not_a_crash() -> None:
    client, models, _ = _client([TimeoutError("read timed out")] * 4, retry_wait=0)
    with pytest.raises(GeminiError, match="TimeoutError"):
        client.structured("p", Answer, model=client.fast_model)
    assert len(models.calls) == 4
    assert not client.quota_exhausted  # a slow network is not an exhausted quota


def _overload() -> errors.ServerError:
    return errors.ServerError(
        503, {"error": {"code": 503, "message": "high demand", "status": "UNAVAILABLE"}}
    )


def test_two_overloaded_calls_in_a_row_open_the_circuit_for_that_model() -> None:
    """Measured 2026-11-28: an overloaded model failed every call after ~3.5 min of retries."""
    client, models, _ = _client([_overload()] * 8 + ['{"score": 3, "note": "ok"}'], retry_wait=0)

    for _ in range(2):
        with pytest.raises(GeminiError):
            client.structured("p", Answer, model=client.smart_model)
    attempts = len(models.calls)
    assert attempts == 8  # 4 attempts per call

    with pytest.raises(GeminiOverloadedError):
        client.structured("p", Answer, model=client.smart_model)
    assert len(models.calls) == attempts  # circuit open: no new request
    assert client.overloaded_models == {"smart-model"}
    # Other models are unaffected (rate limits and overload are per model).
    assert client.structured("p", Answer, model=client.fast_model).score == 3


def test_a_success_resets_the_overload_count() -> None:
    script = [_overload()] * 4 + ['{"score": 1, "note": "a"}'] + [_overload()] * 4
    client, _, _ = _client([*script, '{"score": 2, "note": "b"}'], retry_wait=0)
    with pytest.raises(GeminiError):
        client.structured("p", Answer, model=client.smart_model)
    client.structured("p", Answer, model=client.smart_model)
    with pytest.raises(GeminiError):
        client.structured("p", Answer, model=client.smart_model)
    # Not two in a row, so the next call is still attempted.
    assert client.structured("p", Answer, model=client.smart_model).score == 2


def test_real_client_gets_a_request_timeout() -> None:
    client = GeminiClient(_settings())
    assert client.request_timeout_ms == 60_000


def test_429_is_retried_then_succeeds() -> None:
    client, models, _ = _client([_quota_error(), '{"score": 5, "note": "x"}'], retry_wait=0)
    assert client.structured("p", Answer, model=client.fast_model).score == 5
    assert len(models.calls) == 2
    assert client.calls == 2  # every request counts against the free-tier quota


def test_persistent_429_raises_quota_exhausted_and_stops_further_calls() -> None:
    client, models, _ = _client([_quota_error()] * 4, retry_wait=0)

    with pytest.raises(GeminiQuotaExhaustedError):
        client.structured("p", Answer, model=client.fast_model)
    attempts = len(models.calls)
    assert attempts == 4
    assert client.quota_exhausted

    with pytest.raises(GeminiQuotaExhaustedError):
        client.structured("p", Answer, model=client.fast_model)
    assert len(models.calls) == attempts  # circuit is open: no new request


def test_budget_caps_the_number_of_requests() -> None:
    client, models, _ = _client(['{"score": 1, "note": "a"}'] * 3, max_calls=2)
    client.structured("p", Answer, model=client.fast_model)
    client.structured("p", Answer, model=client.fast_model)
    with pytest.raises(GeminiBudgetExceededError):
        client.structured("p", Answer, model=client.fast_model)
    assert len(models.calls) == 2


def test_invalid_output_raises_gemini_error() -> None:
    client, _, _ = _client(['{"score": 150, "note": "x"}'])
    with pytest.raises(GeminiError):
        client.structured("p", Answer, model=client.fast_model)


def test_non_retryable_client_error_is_not_retried() -> None:
    bad = errors.ClientError(400, {"error": {"code": 400, "message": "bad", "status": "INVALID"}})
    client, models, _ = _client([bad], retry_wait=0)
    with pytest.raises(GeminiError):
        client.structured("p", Answer, model=client.fast_model)
    assert len(models.calls) == 1


@pytest.mark.parametrize("missing", ["gemini_api_key", "gemini_fast_model", "gemini_smart_model"])
def test_missing_settings_raise_a_clear_error(missing: str) -> None:
    with pytest.raises(GeminiNotConfiguredError, match=missing.upper()):
        GeminiClient(_settings(**{missing: None}), genai_client=FakeGenai(FakeModels([])))
