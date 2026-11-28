"""Telegram digest: format top matches as HTML and send via the Bot API."""

from __future__ import annotations

from datetime import date
from html import escape

from pydantic import BaseModel

from jobradar.sources.http import make_client, post_json, safe_error

URL = "https://api.telegram.org/bot{token}/sendMessage"
MAX_MESSAGE_CHARS = 4096
# Remotive and Remote OK API terms require crediting them next to the job link.
SOURCE_CREDITS = {"remotive": "Remotive", "remoteok": "Remote OK"}


class DigestItem(BaseModel):
    title: str
    company: str
    location: str
    url: str
    source: str
    is_watchlist: bool
    llm_score: int | None
    final_score: float
    summary: str
    missing_skills: list[str]


def _format_item(item: DigestItem) -> str:
    score = item.llm_score if item.llm_score is not None else round(item.final_score)
    star = "⭐ " if item.is_watchlist else ""
    where = f"{escape(item.company)} · {escape(item.location or 'Location n/a')}"
    if item.source in SOURCE_CREDITS:
        where += f" (via {SOURCE_CREDITS[item.source]})"
    lines = [
        f'{star}<b>{score}</b> · <a href="{escape(item.url)}">{escape(item.title)}</a>',
        where,
    ]
    if item.summary:
        lines.append(escape(item.summary))
    if item.missing_skills:
        lines.append(f"Missing: {escape(', '.join(item.missing_skills))}")
    return "\n".join(lines)


def format_digest(
    items: list[DigestItem],
    *,
    day: date,
    new_jobs: int | None = None,
    checked: int | None = None,
) -> str:
    """HTML digest. With no items it still says something, so a quiet day is distinguishable
    from a pipeline that didn't run."""
    when = f"{day.day} {day:%b}"
    if not items:
        if new_jobs == 0:
            seen = f" ({checked:,} checked)" if checked else ""
            return (
                f"🎯 <b>JobRadar</b> · {when}\nNo new jobs today{seen}. I'll check again tomorrow."
            )
        return f"🎯 <b>JobRadar</b> · {when}\nNo strong matches today. I'll check again tomorrow."
    count = f"{len(items)} match" + ("" if len(items) == 1 else "es")
    blocks = [f"🎯 <b>JobRadar</b> · {when} · {count}"] + [_format_item(i) for i in items]
    return "\n\n".join(blocks)


def split_message(text: str, limit: int = MAX_MESSAGE_CHARS) -> list[str]:
    """Split on blank lines (item boundaries) so no part exceeds Telegram's limit."""
    parts: list[str] = []
    current = ""
    for block in text.split("\n\n"):
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            parts.append(current)
        current = block[:limit]
    if current:
        parts.append(current)
    return parts


def send_message(token: str, chat_id: str, text: str) -> None:
    """Send ``text`` (HTML) to ``chat_id``, split into several messages if needed."""
    with make_client() as client:
        for part in split_message(text):
            body = {
                "chat_id": chat_id,
                "text": part,
                "parse_mode": "HTML",
                "link_preview_options": {"is_disabled": True},
            }
            try:
                post_json(client, URL.format(token=token), body)
            except Exception as exc:  # the URL holds the bot token: report only a safe summary
                raise RuntimeError(f"Telegram sendMessage failed: {safe_error(exc)}") from None
