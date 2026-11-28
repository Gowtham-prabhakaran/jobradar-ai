"""The only place the pipeline calls Gemini.

Free-tier safeguards: a per-run request budget, a fixed pause between requests, exponential
retry on 429/5xx, and a circuit-breaker that stops all further calls once the quota is exhausted
(so the run can save partial results instead of failing).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from jobradar.config import Settings
from jobradar.tracing import traced

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)
TEMPERATURE = 0.2
MAX_ATTEMPTS = 4
REQUEST_TIMEOUT_MS = 60_000
OVERLOAD_TRIP = 2  # consecutive calls failing on 5xx/timeouts before a model is skipped
RETRYABLE_SERVER_CODES = frozenset({500, 502, 503, 504})


class GeminiError(Exception):
    """A Gemini call failed or returned output that does not match the schema."""


class GeminiNotConfiguredError(GeminiError):
    pass


class GeminiQuotaExhaustedError(GeminiError):
    """429 persisted after retries; no further calls are made this run."""


class GeminiBudgetExceededError(GeminiError):
    """The per-run request budget is used up."""


class GeminiOverloadedError(GeminiError):
    """The model kept failing with 5xx/timeouts; it is skipped for the rest of this run."""


class _GenaiClient(Protocol):
    @property
    def models(self) -> Any: ...


class GeminiClient:
    def __init__(
        self,
        settings: Settings,
        *,
        genai_client: _GenaiClient | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        max_calls: int | None = None,
        retry_wait: float = 10.0,
    ) -> None:
        missing = [
            name.upper()
            for name in ("gemini_api_key", "gemini_fast_model", "gemini_smart_model")
            if not getattr(settings, name)
        ]
        if missing:
            raise GeminiNotConfiguredError(f"Set {', '.join(missing)} in .env or the environment")
        assert settings.gemini_api_key and settings.gemini_fast_model
        assert settings.gemini_smart_model
        self.fast_model: str = settings.gemini_fast_model
        self.smart_model: str = settings.gemini_smart_model
        # Free-tier rate limits are per model (AI Studio, 2026-11-28): Flash-Lite 15 requests/min,
        # Flash 5/min. One shared 4 s gap let re-ranking hit 7/min and burn daily quota on 429s.
        self._delays = {
            self.fast_model: settings.gemini_call_delay_sec,
            self.smart_model: settings.gemini_smart_call_delay_sec,
        }
        if self.fast_model == self.smart_model:  # one model, one limit: use the stricter gap
            self._delays[self.fast_model] = max(
                settings.gemini_call_delay_sec, settings.gemini_smart_call_delay_sec
            )
        # Measured 2026-11-28: rerank calls usually take ~8 s but occasionally hang for minutes.
        # A timeout turns a hang into a retry instead of a stalled run.
        self.request_timeout_ms = REQUEST_TIMEOUT_MS
        self._client: _GenaiClient = genai_client or genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(timeout=self.request_timeout_ms),
        )
        self._sleep = sleep
        self._clock = clock
        self._last_start: dict[str, float] = {}
        self._max_calls = max_calls
        self._retry_wait = retry_wait
        self.calls = 0
        self.quota_exhausted = False
        # Per-model overload circuit-breaker (measured 2026-11-28: an overloaded model failed every
        # call after ~3.5 min of retries, so a run would spend ~40 min failing job after job).
        self.overloaded_models: set[str] = set()
        self._consecutive_failures: dict[str, int] = {}

    def _record_server_failure(self, model: str) -> None:
        count = self._consecutive_failures.get(model, 0) + 1
        self._consecutive_failures[model] = count
        if count >= OVERLOAD_TRIP:
            self.overloaded_models.add(model)
            logger.warning(
                "Gemini %s overloaded (%d failed calls in a row); skipping it", model, count
            )

    def _pace(self, model: str) -> None:
        """Keep each model's gap between request *starts* (its free-tier rate limit); time
        already spent waiting on a slow response counts towards the gap."""
        last = self._last_start.get(model)
        if last is not None:
            delay = self._delays.get(model, max(self._delays.values()))
            remaining = delay - (self._clock() - last)
            if remaining > 0:
                self._sleep(remaining)
        self._last_start[model] = self._clock()

    def _request(self, prompt: str, schema: type[BaseModel], model: str) -> str:
        if self._max_calls is not None and self.calls >= self._max_calls:
            raise GeminiBudgetExceededError(f"Gemini budget of {self._max_calls} requests used")
        self._pace(model)
        self.calls += 1
        response = self._client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=TEMPERATURE,
            ),
        )
        return str(response.text or "")

    @traced("gemini.structured", as_type="generation")
    def structured(self, prompt: str, schema: type[T], *, model: str) -> T:
        """Call ``model`` with a JSON response schema and return the validated object."""
        if self.quota_exhausted:
            raise GeminiQuotaExhaustedError("Gemini quota exhausted earlier in this run")
        if model in self.overloaded_models:
            raise GeminiOverloadedError(f"Gemini {model} overloaded earlier in this run")
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                text = self._request(prompt, schema, model)
                break
            except GeminiError:
                raise
            except errors.APIError as exc:
                rate_limited = exc.code == 429
                retryable = rate_limited or exc.code in RETRYABLE_SERVER_CODES
                if not retryable:
                    raise GeminiError(f"Gemini error {exc.code}: {exc.status}") from exc
                if attempt == MAX_ATTEMPTS:
                    if rate_limited:
                        self.quota_exhausted = True
                        logger.warning("Gemini quota exhausted after %d attempts", attempt)
                        raise GeminiQuotaExhaustedError(
                            "Gemini returned 429 after retries"
                        ) from exc
                    self._record_server_failure(model)
                    raise GeminiError(f"Gemini error {exc.code} after retries") from exc
                wait = self._retry_wait * 2 ** (attempt - 1)
                logger.info("Gemini %s; retrying in %.0fs (attempt %d)", exc.code, wait, attempt)
                self._sleep(wait)
            except Exception as exc:  # timeouts and network errors from the SDK's HTTP client
                name = type(exc).__name__
                if attempt == MAX_ATTEMPTS:
                    self._record_server_failure(model)
                    raise GeminiError(f"Gemini request failed after retries: {name}") from exc
                wait = self._retry_wait * 2 ** (attempt - 1)
                logger.info("Gemini %s; retrying in %.0fs (attempt %d)", name, wait, attempt)
                self._sleep(wait)
        self._consecutive_failures[model] = 0  # the model answered
        try:
            return schema.model_validate_json(text)
        except ValidationError as exc:
            raise GeminiError(f"Gemini output did not match {schema.__name__}") from exc
