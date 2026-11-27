"""Structured-output schemas for every Gemini call."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Seniority = Literal["junior", "mid", "senior"]


class SkillYears(BaseModel):
    skill: str
    years: float = Field(ge=0)


class ResumeProfile(BaseModel):
    """The owner's resume, parsed once (and again only when the resume changes)."""

    skills: list[str]
    # DECISION: a list of {skill, years} instead of dict[str, float]; Gemini's response schema
    # does not support free-form object keys reliably.
    years_by_skill: list[SkillYears]
    domains: list[str]
    seniority: Seniority
    target_titles: list[str]
    total_years: float = Field(ge=0)
    education: list[str]


class JobRequirements(BaseModel):
    """A job description normalised into comparable requirements."""

    must_have: list[str]
    nice_to_have: list[str]
    min_years: float | None = Field(default=None, ge=0)
    seniority: Literal["junior", "mid", "senior", "unknown"]
    location_type: Literal["remote", "hybrid", "onsite", "unknown"]
    domain: str


class FitAssessment(BaseModel):
    """Gemini's judgement of how well the owner fits one job."""

    llm_score: int = Field(ge=0, le=100)
    verdict: Literal["strong", "possible", "weak"]
    matched_skills: list[str]
    missing_skills: list[str]
    summary: str = Field(description="At most 40 words.")
