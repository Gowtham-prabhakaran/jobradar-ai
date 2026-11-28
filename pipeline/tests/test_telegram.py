from __future__ import annotations

import json
from datetime import date

import httpx
import pytest
import respx

from jobradar.notify.telegram import (
    MAX_MESSAGE_CHARS,
    DigestItem,
    format_digest,
    send_message,
    split_message,
)

ITEM = DigestItem(
    title="LLM Engineer <Platform>",
    company="Acme & Co",
    location="Chennai",
    url="https://example.com/jobs/1?a=1&b=2",
    source="greenhouse",
    is_watchlist=False,
    llm_score=86,
    final_score=78.2,
    summary="Strong Python + LangGraph match; lacks AWS.",
    missing_skills=["AWS", "Kubernetes"],
)


def test_digest_lists_score_link_company_summary_and_missing_skills() -> None:
    text = format_digest([ITEM], day=date(2026, 11, 28))

    assert "28 Nov" in text and "1 match" in text
    assert "<b>86</b>" in text
    assert (
        '<a href="https://example.com/jobs/1?a=1&amp;b=2">LLM Engineer &lt;Platform&gt;</a>' in text
    )
    assert "Acme &amp; Co · Chennai" in text
    assert "Strong Python + LangGraph match; lacks AWS." in text
    assert "Missing: AWS, Kubernetes" in text
    assert "⭐" not in text


def test_watchlist_jobs_get_a_star_and_aggregators_are_credited() -> None:
    remotive = ITEM.model_copy(update={"source": "remotive", "is_watchlist": True})
    remoteok = ITEM.model_copy(update={"source": "remoteok"})
    text = format_digest([remotive, remoteok], day=date(2026, 11, 28))

    lines = [line for line in text.splitlines() if "<b>86</b>" in line]
    assert lines[0].startswith("⭐")
    assert not lines[1].startswith("⭐")
    assert "via Remotive" in text and "via Remote OK" in text


def test_empty_digest_says_no_strong_matches() -> None:
    text = format_digest([], day=date(2026, 11, 28))
    assert "No strong matches today" in text


def test_split_message_respects_telegram_limit_on_item_boundaries() -> None:
    text = "\n\n".join(f"item {i} " + "x" * 900 for i in range(10))
    parts = split_message(text)
    assert len(parts) > 1
    assert all(len(p) <= MAX_MESSAGE_CHARS for p in parts)
    assert "\n\n".join(parts) == text


@respx.mock
def test_send_message_posts_html_without_previews() -> None:
    route = respx.post("https://api.telegram.org/botTOKEN/sendMessage").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    send_message("TOKEN", "123", "<b>hi</b>")
    body = json.loads(route.calls[0].request.content)
    assert body == {
        "chat_id": "123",
        "text": "<b>hi</b>",
        "parse_mode": "HTML",
        "link_preview_options": {"is_disabled": True},
    }


@respx.mock
def test_send_message_error_does_not_leak_token() -> None:
    respx.post(url__startswith="https://api.telegram.org/").mock(return_value=httpx.Response(401))
    with pytest.raises(RuntimeError) as info:
        send_message("SECRET-TOKEN", "123", "hi")
    assert "SECRET" not in str(info.value) and "401" in str(info.value)


def test_quiet_day_message_says_nothing_new_and_how_many_were_checked() -> None:
    text = format_digest([], day=date(2026, 11, 29), new_jobs=0, checked=6608)
    assert "No new jobs today" in text and "6,608 checked" in text
    assert "No strong matches" not in text


def test_new_jobs_but_none_strong_keeps_the_original_message() -> None:
    text = format_digest([], day=date(2026, 11, 29), new_jobs=12, checked=6608)
    assert "No strong matches today" in text
