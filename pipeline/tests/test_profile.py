from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from jobradar.llm.schemas import ResumeProfile, SkillYears
from jobradar.resume.profile import build_profile, summary_text, text_hash

PROFILE = ResumeProfile(
    skills=["Python", "LangGraph", "RAG", "PostgreSQL"],
    years_by_skill=[SkillYears(skill="Python", years=3.0)],
    domains=["LLM applications", "fintech"],
    seniority="mid",
    target_titles=["AI Engineer", "LLM Engineer"],
    total_years=3.0,
    education=["B.E. Computer Science"],
)


class FakeGemini:
    fast_model = "fast"
    smart_model = "smart"

    def __init__(self) -> None:
        self.prompts: list[str] = []

    def structured(self, prompt: str, schema: type[Any], *, model: str) -> Any:
        assert schema is ResumeProfile and model == "fast"
        self.prompts.append(prompt)
        return PROFILE


def fake_embed(texts: Sequence[str]) -> list[list[float]]:
    return [[0.1, 0.2, 0.3] for _ in texts]


def test_summary_text_mentions_titles_seniority_skills_and_domains() -> None:
    text = summary_text(PROFILE)
    for part in ("AI Engineer", "mid", "LangGraph", "fintech", "3.0 years"):
        assert part in text


def test_text_hash_is_stable_sha256() -> None:
    assert text_hash("abc") == text_hash("abc")
    assert len(text_hash("abc")) == 64


def test_build_profile_sends_only_stripped_text_to_gemini() -> None:
    gemini = FakeGemini()
    raw = "Priya Ramanathan\npriya@example.com +91 98765 43210\nPython, LangGraph, RAG"

    record = build_profile(raw, gemini=gemini, embed=fake_embed)

    sent = gemini.prompts[0]
    assert "priya@example.com" not in sent and "98765" not in sent and "Ramanathan" not in sent
    assert "Python, LangGraph, RAG" in sent
    assert record.parsed == PROFILE
    assert record.embedding == [0.1, 0.2, 0.3]
    assert record.prompt_version == "parse_resume.v1"
    assert record.raw_text_hash == text_hash(record.stripped_text)
    assert record.summary_text == summary_text(PROFILE)
