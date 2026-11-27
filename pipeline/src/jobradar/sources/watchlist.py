"""Company watchlist matching and the title rule shared by sources and the rule filter."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from difflib import SequenceMatcher

from jobradar.sources.models import JobIn

# Aggregators list many employers; only their results are checked against the watchlist.
AGGREGATOR_SOURCES = frozenset({"jooble", "remotive", "remoteok"})
# Legal-form words that should not affect a company-name match.
_LEGAL_SUFFIXES = frozenset(
    {"ltd", "limited", "pvt", "private", "inc", "llp", "llc", "corp", "corporation", "co", "plc"}
)
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
FUZZY_THRESHOLD = 0.9


def _tokens(name: str) -> list[str]:
    return [t for t in _NON_ALNUM.split(name.lower().replace("&", " and ")) if t]


def _core_tokens(name: str) -> list[str]:
    return [t for t in _tokens(name) if t not in _LEGAL_SUFFIXES]


def is_watchlisted(company: str, watchlist: Iterable[str]) -> bool:
    """True if ``company`` matches a watchlist entry.

    Matches when every word of the entry appears in the company name ("Accenture Solutions
    Pvt Ltd" ~ "Accenture"), when the names are equal ignoring spaces ("HCL Tech" ~ "HCLTech"),
    or when they are near-identical (similarity >= 0.9, so "Infosy" ~ "Infosys").
    """
    company_tokens = _core_tokens(company)
    if not company_tokens:
        return False
    company_set = set(company_tokens)
    company_compact = "".join(company_tokens)
    for entry in watchlist:
        entry_tokens = _core_tokens(entry)
        if not entry_tokens:
            continue
        entry_compact = "".join(entry_tokens)
        if set(entry_tokens) <= company_set or entry_compact == company_compact:
            return True
        if SequenceMatcher(None, entry_compact, company_compact).ratio() >= FUZZY_THRESHOLD:
            return True
    return False


def tag_watchlist(jobs: Sequence[JobIn], watchlist: Sequence[str]) -> list[JobIn]:
    """Return ``jobs`` with ``is_watchlist`` set on aggregator jobs from watchlisted companies."""
    return [
        job.model_copy(update={"is_watchlist": True})
        if job.source in AGGREGATOR_SOURCES and is_watchlisted(job.company_name, watchlist)
        else job
        for job in jobs
    ]


def title_allowed(title: str, exclude_keywords: Iterable[str]) -> bool:
    """False if the title contains any excluded keyword as whole words (case-insensitive)."""
    lowered = title.lower()
    return not any(
        re.search(rf"\b{re.escape(keyword.lower())}\b", lowered) for keyword in exclude_keywords
    )
