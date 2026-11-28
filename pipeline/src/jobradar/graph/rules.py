"""The rule filter: cheap checks that run before any embedding or LLM work."""

from __future__ import annotations

import re
from collections.abc import Sequence

from jobradar.sources.watchlist import title_allowed

# A remote job's location that names no place at all is treated as unrestricted.
_OPEN_REMOTE = re.compile(r"^\W*(remote|anywhere|remote\W+anywhere)?\W*$", re.IGNORECASE)


def _mentions_any(text: str, words: Sequence[str]) -> bool:
    """Whole-word, case-insensitive: "India" matches "Remote - India" but not "Indiana"."""
    return any(re.search(rf"\b{re.escape(w)}\b", text, re.IGNORECASE) for w in words)


def passes_rules(
    title: str,
    location: str,
    remote: bool,
    exclude_title_keywords: Sequence[str],
    allowed_locations: Sequence[str],
    remote_regions: Sequence[str],
) -> bool:
    """Title has no excluded keyword, and the job is in an allowed location, or is remote and
    open to the owner: its location is blank/"Remote"/"Anywhere" or names an allowed region.

    DECISION (owner-approved): "remote anywhere" let US-only remote roles through (the first
    digest's top match was a New York "remote" role), so remote jobs must be open to India.
    """
    if not title_allowed(title, exclude_title_keywords):
        return False
    if _mentions_any(location, allowed_locations):
        return True
    if not remote:
        return False
    return bool(_OPEN_REMOTE.match(location)) or _mentions_any(location, remote_regions)
