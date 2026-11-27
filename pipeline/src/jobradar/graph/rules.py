"""The rule filter: cheap checks that run before any embedding or LLM work."""

from __future__ import annotations

from collections.abc import Sequence

from jobradar.sources.watchlist import title_allowed


def passes_rules(
    title: str,
    location: str,
    remote: bool,
    exclude_title_keywords: Sequence[str],
    allowed_locations: Sequence[str],
) -> bool:
    """Title has no excluded keyword, and the job is remote or in an allowed location."""
    if not title_allowed(title, exclude_title_keywords):
        return False
    if remote:
        return True
    lowered = location.lower()
    return any(place.lower() in lowered for place in allowed_locations)
