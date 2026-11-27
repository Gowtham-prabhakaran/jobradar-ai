"""Optional Langfuse tracing: active only when LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are set.

``@traced`` wraps a function with Langfuse's ``observe`` but decides at call time whether to
use it, so importing modules never initialises (or warns about) an unconfigured Langfuse client.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any, Literal

from jobradar.config import Settings

logger = logging.getLogger(__name__)

ObservationType = Literal["generation", "span", "chain", "tool", "retriever", "embedding"]
_state = {"enabled": False}


def init_tracing(settings: Settings) -> bool:
    """Create the Langfuse client if keys are configured; return whether tracing is on."""
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        logger.info("Langfuse tracing disabled: no keys")
        _state["enabled"] = False
        return False
    from langfuse import Langfuse

    Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key.get_secret_value(),
        host=settings.langfuse_host,
    )
    _state["enabled"] = True
    logger.info("Langfuse tracing enabled")
    return True


def flush_tracing() -> None:
    if _state["enabled"]:
        from langfuse import get_client

        get_client().flush()


def traced[F: Callable[..., Any]](name: str, as_type: ObservationType = "span") -> Callable[[F], F]:
    def decorate(func: F) -> F:
        observed: Callable[..., Any] | None = None

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            nonlocal observed
            if not _state["enabled"]:
                return func(*args, **kwargs)
            if observed is None:
                from langfuse import observe

                observed = observe(name=name, as_type=as_type)(func)
            return observed(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorate
