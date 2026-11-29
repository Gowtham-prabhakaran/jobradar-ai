"""Remove personal information from resume text before any of it is sent to Gemini.

Gemini free-tier prompts may be used by Google to improve its products, so the resume is reduced
to what matching needs. Removed: name, email addresses, phone numbers, postal addresses and URLs.
GitHub/LinkedIn profile URLs become [GITHUB_PROFILE]/[LINKEDIN_PROFILE] when the name is removed
(they usually contain it), and are kept verbatim with ``remove_name=False`` (PLAN.md's rule).
"""

from __future__ import annotations

import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# A URL with a scheme or www., or a bare domain followed by a path (so "ASP.NET" is not a URL).
_URL = re.compile(r"(?:https?://|www\.)[^\s|,;]+|\b[\w-]+(?:\.[\w-]+)+/[^\s|,;]*", re.IGNORECASE)
_KEEP_URL = re.compile(r"^(?:https?://)?(?:www\.)?(?:github\.com/|linkedin\.com/in/)", re.I)
# Digit runs with optional country code; only 10-13 digits counts as a phone number.
_PHONE = re.compile(
    r"(?<![\w/])(?:\(\+?\d{1,3}\)[ \t]?|\+\d{1,3}[ \t-]?)?\d[\d \t-]{6,16}\d(?![\w/])"
)
_ADDRESS_LINE = [
    # "Flat 4B", "Plot 12", "Door No. 5", "Sector 21", "Floor 3"
    re.compile(
        r"\b(?:flat|plot|door|house|apt|apartment|block|sector|floor)\b"
        r"\.?\s*(?:no\.?)?\s*[#:]?\s*\d",
        re.I,
    ),
    # "12 Lake View Road", "4th Cross Street", "22 Anna Nagar"
    re.compile(
        r"\d+\w*,?\s+(?:[A-Za-z]+\s+){0,4}"
        r"(?:road|rd|street|st|lane|nagar|colony|layout|avenue|cross)\b",
        re.I,
    ),
    # "Chennai 600040", "Bengaluru - 560001" at the end of a line (Indian PIN code)
    re.compile(r"[A-Za-z]+\s*[-,]?\s*[1-9]\d{5}\s*$"),
]  # fmt: skip
# Words that mark a line as a heading or label, never a name.
_NOT_NAME_WORDS = {
    "resume", "curriculum", "vitae", "cv", "profile", "summary", "contact", "professional",
    "experience", "education", "skills", "objective", "projects", "technical", "work",
    "about", "certifications", "engineer", "developer", "scientist", "analyst",
}  # fmt: skip
_NAME_WORD = re.compile(r"^[A-Za-z][A-Za-z.'-]*$")
NAME_SEARCH_LINES = 3


def _looks_like_name(line: str) -> bool:
    words = line.split()
    if not 2 <= len(words) <= 4 or len(line) > 40:
        return False
    return all(_NAME_WORD.match(w) and w.lower() not in _NOT_NAME_WORDS for w in words)


def _detect_name(text: str) -> str | None:
    """The first of the first 3 non-empty lines that looks like a name (2-4 alphabetic words).

    PDF extraction does not always keep visual order, so the name may follow a contact line.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()][:NAME_SEARCH_LINES]
    return next((line for line in lines if _looks_like_name(line)), None)


def _replace_phone(match: re.Match[str]) -> str:
    digits = sum(ch.isdigit() for ch in match.group(0))
    return "[PHONE]" if 10 <= digits <= 13 else match.group(0)


def strip_pii(text: str, *, remove_name: bool = True) -> str:
    name = _detect_name(text) if remove_name else None
    kept: list[str] = []

    def replace_url(match: re.Match[str]) -> str:
        url = match.group(0).rstrip(".)")
        tail = match.group(0)[len(url) :]
        if _KEEP_URL.match(url):
            if remove_name:
                # DECISION: handles usually contain the owner's name, so when the name is removed
                # they become markers (PLAN.md keeps them; the owner chose to strip the name).
                marker = "GITHUB" if "github.com" in url.lower() else "LINKEDIN"
                return f"[{marker}_PROFILE]{tail}"
            kept.append(url)
            return f"\x00{len(kept) - 1}\x00{tail}"
        return f"[URL]{tail}"

    out = _EMAIL.sub("[EMAIL]", text)
    out = _URL.sub(replace_url, out)  # kept handles are masked so the name pass skips them
    out = "\n".join(
        "[ADDRESS]" if any(p.search(line) for p in _ADDRESS_LINE) else line
        for line in out.splitlines()
    )
    out = _PHONE.sub(_replace_phone, out)
    if name:
        out = re.sub(re.escape(name), "[NAME]", out, flags=re.IGNORECASE)
        for token in {w.strip(".'-") for w in name.split()}:
            if len(token) >= 3:
                out = re.sub(rf"\b{re.escape(token)}\b", "[NAME]", out, flags=re.IGNORECASE)
    for i, url in enumerate(kept):
        out = out.replace(f"\x00{i}\x00", url)
    return out
