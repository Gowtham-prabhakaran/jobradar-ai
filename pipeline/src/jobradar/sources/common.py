"""Helpers shared by the source parsers."""

from __future__ import annotations

import hashlib
import html
import re
from datetime import UTC, datetime

from bs4 import BeautifulSoup

MAX_DESCRIPTION_CHARS = 8000

_BLANK_LINES = re.compile(r"\n\s*\n+")
_SPACES = re.compile(r"[ \t\r\f\v\xa0]+")
_EXTRA_FRACTION = re.compile(r"(\.\d{6})\d+")
_BLOCK_TAGS = [
    "p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6",
    "tr", "table", "section", "article", "header", "footer", "blockquote", "pre",
]  # fmt: skip


def dedupe_hash(company: str, title: str, location: str) -> str:
    """sha256 of ``company|title|location``, lower-cased, so re-posts collapse to one job."""
    return hashlib.sha256(f"{company}|{title}|{location}".lower().encode("utf-8")).hexdigest()


def strip_html(raw: str | None, limit: int = MAX_DESCRIPTION_CHARS) -> str:
    """Convert (possibly entity-escaped) HTML to plain text, one block per line, truncated."""
    if not raw:
        return ""
    # Greenhouse sends HTML-escaped markup (&lt;p&gt;); unescape until stable.
    text = raw
    for _ in range(3):
        unescaped = html.unescape(text)
        if unescaped == text:
            break
        text = unescaped
    soup = BeautifulSoup(text, "html.parser")
    # Only block-level elements start a new line; inline tags (<strong>, <a>) stay in-line.
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(_BLOCK_TAGS):
        block.insert_before("\n")
        block.insert_after("\n")
    plain = soup.get_text()
    lines = (_SPACES.sub(" ", line).strip() for line in plain.splitlines())
    cleaned = _BLANK_LINES.sub("\n", "\n".join(line for line in lines if line))
    return cleaned[:limit]


def parse_iso_datetime(value: str | None) -> datetime | None:
    """Parse an ISO-8601 timestamp into an aware UTC datetime; ``None`` if missing or invalid."""
    if not value:
        return None
    # Some APIs (Jooble) send 7 fractional-second digits; Python accepts at most 6.
    value = _EXTRA_FRACTION.sub(r"\1", value.strip())
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def looks_remote(*texts: str | None) -> bool:
    return any("remote" in t.lower() for t in texts if t)
