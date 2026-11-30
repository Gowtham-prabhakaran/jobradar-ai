"""Build the owner's profile: strip PII -> Gemini parse -> summary text -> local embedding."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from pydantic import BaseModel, Field

from jobradar.llm.prompts import load_prompt
from jobradar.llm.schemas import ResumeProfile, SkillYears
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


class ProfileOverrides(BaseModel):
    """The owner's corrections to Gemini's parse, edited in the dashboard (profile.overrides)."""

    add_skills: list[str] = Field(default_factory=list)
    remove_skills: list[str] = Field(default_factory=list)
    target_titles: list[str] | None = None
    years: dict[str, float] = Field(default_factory=dict)


def apply_overrides(
    parsed: ResumeProfile, overrides: ProfileOverrides | Mapping[str, Any] | None
) -> ResumeProfile:
    """The profile the pipeline matches with: Gemini's parse plus the owner's corrections."""
    edits = (
        overrides
        if isinstance(overrides, ProfileOverrides)
        else ProfileOverrides.model_validate(overrides or {})
    )
    removed = {s.casefold() for s in edits.remove_skills}
    skills = [s for s in parsed.skills if s.casefold() not in removed]
    seen = {s.casefold() for s in skills}
    for skill in edits.add_skills:
        clean = skill.strip()
        if clean and clean.casefold() not in seen and clean.casefold() not in removed:
            skills.append(clean)
            seen.add(clean.casefold())

    years = {y.skill: y.years for y in parsed.years_by_skill if y.skill.casefold() not in removed}
    for skill, value in edits.years.items():
        if value >= 0 and skill.casefold() not in removed:
            match = next((k for k in years if k.casefold() == skill.casefold()), skill)
            years[match] = value

    return parsed.model_copy(
        update={
            "skills": skills,
            "years_by_skill": [SkillYears(skill=k, years=v) for k, v in years.items()],
            "target_titles": (
                edits.target_titles if edits.target_titles is not None else parsed.target_titles
            ),
        }
    )


def needs_reembed(row: Mapping[str, Any]) -> bool:
    """True when the owner edited the profile after its embedding was last built."""
    edited = row.get("overrides_updated_at")
    if not edited:
        return False
    embedded = row.get("embedded_at")
    if not embedded:
        return True
    return _ts(edited) > _ts(embedded)


def _ts(value: str | datetime) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(value)


def build_profile(
    raw_text: str,
    *,
    gemini: StructuredLLM,
    embed: Embed,
    overrides: Mapping[str, Any] | None = None,
) -> ProfileRecord:
    """Parse the resume; the summary and embedding include the owner's saved corrections."""
    stripped = strip_pii(raw_text)
    prompt = load_prompt("parse_resume")
    parsed: ResumeProfile = gemini.structured(
        prompt.render(resume_text=stripped), ResumeProfile, model=gemini.fast_model
    )
    summary = summary_text(apply_overrides(parsed, overrides))
    return ProfileRecord(
        stripped_text=stripped,
        raw_text_hash=text_hash(stripped),
        parsed=parsed,
        summary_text=summary,
        embedding=embed([summary])[0],
        prompt_version=prompt.version,
    )
