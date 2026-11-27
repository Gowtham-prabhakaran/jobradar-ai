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
RETRYABLE_SERVER_CODES = frozenset({500, 502, 503, 504})


class GeminiError(Exception):
    """A Gemini call failed or returned output that does not match the schema."""


class GeminiNotConfiguredError(GeminiError):
    pass


class GeminiQuotaExhaustedError(GeminiError):
    """429 persisted after retries; no further calls are made this run."""


class GeminiBudgetExceededError(GeminiError):
    """The per-run request budget is used up."""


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
        self._delay = settings.gemini_call_delay_sec
        # Measured 2026-11-28: rerank calls usually take ~8 s but occasionally hang for minutes.
        # A timeout turns a hang into a retry instead of a stalled run.
        self.request_timeout_ms = REQUEST_TIMEOUT_MS
        self._client: _GenaiClient = genai_client or genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(timeout=self.request_timeout_ms),
        )
        self._sleep = sleep
        self._clock = clock
        self._last_start: float | None = None
        self._max_calls = max_calls
        self._retry_wait = retry_wait
        self.calls = 0
        self.quota_exhausted = False

    def _pace(self) -> None:
        """Keep at least ``delay`` seconds between request *starts* (the free-tier rate limit);
        time already spent waiting on a slow response counts towards the gap."""
        if self._last_start is not None:
            remaining = self._delay - (self._clock() - self._last_start)
            if remaining > 0:
                self._sleep(remaining)
        self._last_start = self._clock()

    def _request(self, prompt: str, schema: type[BaseModel], model: str) -> str:
        if self._max_calls is not None and self.calls >= self._max_calls:
            raise GeminiBudgetExceededError(f"Gemini budget of {self._max_calls} requests used")
        self._pace()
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
                    raise GeminiError(f"Gemini error {exc.code} after retries") from exc
                wait = self._retry_wait * 2 ** (attempt - 1)
                logger.info("Gemini %s; retrying in %.0fs (attempt %d)", exc.code, wait, attempt)
                self._sleep(wait)
            except Exception as exc:  # timeouts and network errors from the SDK's HTTP client
                name = type(exc).__name__
                if attempt == MAX_ATTEMPTS:
                    raise GeminiError(f"Gemini request failed after retries: {name}") from exc
                wait = self._retry_wait * 2 ** (attempt - 1)
                logger.info("Gemini %s; retrying in %.0fs (attempt %d)", name, wait, attempt)
                self._sleep(wait)
        try:
            return schema.model_validate_json(text)
        except ValidationError as exc:
            raise GeminiError(f"Gemini output did not match {schema.__name__}") from exc
