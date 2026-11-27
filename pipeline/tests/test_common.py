from __future__ import annotations

import hashlib

from jobradar.sources.common import MAX_DESCRIPTION_CHARS, dedupe_hash, strip_html
from jobradar.sources.models import JobIn


def test_dedupe_hash_is_sha256_of_lowercased_pipe_joined_fields() -> None:
    expected = hashlib.sha256(b"acme|ai engineer|chennai").hexdigest()
    assert dedupe_hash("Acme", "AI Engineer", "Chennai") == expected


def test_dedupe_hash_is_case_insensitive_and_stable() -> None:
    a = dedupe_hash("ACME", "ai ENGINEER", "chennai")
    b = dedupe_hash("acme", "AI Engineer", "CHENNAI")
    assert a == b == dedupe_hash("acme", "AI Engineer", "CHENNAI")


def test_dedupe_hash_differs_when_any_field_differs() -> None:
    base = dedupe_hash("Acme", "AI Engineer", "Chennai")
    assert dedupe_hash("Acme", "AI Engineer", "Bengaluru") != base
    assert dedupe_hash("Acme", "ML Engineer", "Chennai") != base


def test_jobin_exposes_dedupe_hash_and_includes_it_in_dump() -> None:
    job = JobIn(
        source="lever",
        external_id="1",
        company_name="Acme",
        title="AI Engineer",
        location="Chennai",
        url="https://example.com/1",
    )
    assert job.dedupe_hash == dedupe_hash("Acme", "AI Engineer", "Chennai")
    assert job.model_dump(mode="json")["dedupe_hash"] == job.dedupe_hash


def test_strip_html_removes_tags_and_collapses_whitespace() -> None:
    html = "<div><strong>About us</strong></div>\n<ul><li>Python</li><li>SQL</li></ul>"
    assert strip_html(html) == "About us\nPython\nSQL"


def test_strip_html_keeps_inline_tags_on_one_line() -> None:
    html = "<p>Build <strong>AI</strong> agents with <a href='#'>LangGraph</a>.<br>Remote OK</p>"
    assert strip_html(html) == "Build AI agents with LangGraph.\nRemote OK"


def test_strip_html_unescapes_entity_encoded_html() -> None:
    # Greenhouse returns its content HTML-escaped.
    assert strip_html("&lt;p&gt;Build &amp;amp; ship&lt;/p&gt;") == "Build & ship"


def test_strip_html_truncates_to_limit() -> None:
    assert len(strip_html("x" * (MAX_DESCRIPTION_CHARS + 500))) == MAX_DESCRIPTION_CHARS
    assert MAX_DESCRIPTION_CHARS == 8000


def test_strip_html_handles_none_and_empty() -> None:
    assert strip_html(None) == ""
    assert strip_html("") == ""
