"""Build the owner's profile: strip PII -> Gemini parse -> summary text -> local embedding."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from jobradar.llm.prompts import load_prompt
from jobradar.llm.schemas import ResumeProfile
from jobradar.resume.pii import strip_pii

Embed = Callable[[Sequence[str]], list[list[float]]]


class StructuredLLM(Protocol):
    fast_model: str

    def structured(self, prompt: str, schema: type[Any], *, model: str) -> Any: ...


@dataclass(frozen=True)
class ProfileRecord:
    stripped_text: str
    raw_text_hash: str
    parsed: ResumeProfile
    summary_text: str
    embedding: list[float]
    prompt_version: str


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def summary_text(profile: ResumeProfile) -> str:
    """The text embedded for matching: what the owner is looking for and can do."""
    return (
        f"{', '.join(profile.target_titles)}. "
        f"Seniority: {profile.seniority}, {profile.total_years:.1f} years of experience. "
        f"Skills: {', '.join(profile.skills)}. "
        f"Domains: {', '.join(profile.domains)}."
    )


def build_profile(raw_text: str, *, gemini: StructuredLLM, embed: Embed) -> ProfileRecord:
    stripped = strip_pii(raw_text)
    prompt = load_prompt("parse_resume")
    parsed: ResumeProfile = gemini.structured(
        prompt.render(resume_text=stripped), ResumeProfile, model=gemini.fast_model
    )
    summary = summary_text(parsed)
    return ProfileRecord(
        stripped_text=stripped,
        raw_text_hash=text_hash(stripped),
        parsed=parsed,
        summary_text=summary,
        embedding=embed([summary])[0],
        prompt_version=prompt.version,
    )
