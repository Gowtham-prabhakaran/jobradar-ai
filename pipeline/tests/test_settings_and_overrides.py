from __future__ import annotations

from typing import Any

import pytest

from jobradar import main
from jobradar.companies_config import load_companies_config, resolve_search_settings
from jobradar.graph.nodes import effective_profile
from jobradar.llm.schemas import ResumeProfile, SkillYears
from jobradar.resume.profile import apply_overrides, needs_reembed

PARSED = ResumeProfile(
    skills=["Python", "TypeScript", "Angular"],
    years_by_skill=[SkillYears(skill="Python", years=3), SkillYears(skill="Angular", years=1)],
    domains=["web"],
    seniority="mid",
    target_titles=["AI Engineer"],
    total_years=3.5,
    education=["B.E."],
)


def test_overrides_add_remove_skills_case_insensitively_and_keep_order() -> None:
    edited = apply_overrides(
        PARSED, {"add_skills": ["LangGraph", "python", " "], "remove_skills": ["angular"]}
    )
    assert edited.skills == ["Python", "TypeScript", "LangGraph"]
    assert [y.skill for y in edited.years_by_skill] == ["Python"]  # removed skill's years go too


def test_overrides_replace_titles_and_correct_years() -> None:
    edited = apply_overrides(
        PARSED,
        {"target_titles": ["GenAI Engineer", "LLM Engineer"], "years": {"python": 4, "Go": 1}},
    )
    assert edited.target_titles == ["GenAI Engineer", "LLM Engineer"]
    years = {y.skill: y.years for y in edited.years_by_skill}
    assert years == {"Python": 4, "Angular": 1, "Go": 1}


def test_no_overrides_returns_the_parse_unchanged() -> None:
    assert apply_overrides(PARSED, None) == PARSED
    assert apply_overrides(PARSED, {}) == PARSED


def test_needs_reembed_only_after_an_edit_newer_than_the_embedding() -> None:
    assert not needs_reembed(
        {"overrides_updated_at": None, "embedded_at": "2026-11-30T10:00:00+00:00"}
    )
    assert needs_reembed({"overrides_updated_at": "2026-11-30T10:00:00+00:00", "embedded_at": None})
    assert needs_reembed(
        {
            "overrides_updated_at": "2026-11-30T11:00:00+00:00",
            "embedded_at": "2026-11-30T10:00:00+00:00",
        }
    )
    assert not needs_reembed(
        {
            "overrides_updated_at": "2026-11-30T09:00:00+00:00",
            "embedded_at": "2026-11-30T10:00:00+00:00",
        }
    )


def test_saved_search_settings_win_over_the_yaml() -> None:
    file_config = load_companies_config()
    assert resolve_search_settings(file_config, None) == file_config.search_settings()
    saved = resolve_search_settings(
        file_config,
        {"search_queries": ["LLM engineer"], "locations": ["Remote"], "remote_regions": None},
    )
    assert saved.search_queries == ["LLM engineer"]
    assert saved.locations == ["Remote"]
    assert saved.remote_regions == []  # an emptied list stays empty; the YAML is not merged in


def test_effective_profile_applies_overrides_for_the_rerank_prompt() -> None:
    row = {"parsed": PARSED.model_dump(), "overrides": {"add_skills": ["RAG"]}}
    assert effective_profile(row)["skills"] == ["Python", "TypeScript", "Angular", "RAG"]
    assert effective_profile(None) == {}


class FakeRepo:
    def __init__(self, row: dict[str, Any]) -> None:
        self.row = row
        self.saved: tuple[str, list[float]] | None = None

    def get_profile(self) -> dict[str, Any]:
        return self.row

    def set_profile_embedding(self, summary: str, embedding: list[float]) -> None:
        self.saved = (summary, embedding)


@pytest.mark.parametrize("dry_run", [False, True])
def test_refresh_re_embeds_an_edited_profile_except_on_dry_runs(
    monkeypatch: pytest.MonkeyPatch, dry_run: bool
) -> None:
    fake = FakeRepo(
        {
            "parsed": PARSED.model_dump(),
            "overrides": {"add_skills": ["RAG"]},
            "overrides_updated_at": "2026-11-30T11:00:00+00:00",
            "embedded_at": "2026-11-30T10:00:00+00:00",
        }
    )
    monkeypatch.setattr(main, "repo", fake)
    monkeypatch.setattr(main, "embed", lambda texts: [[0.5, 0.5] for _ in texts])

    assert main.refresh_edited_profile(dry_run=dry_run) is (not dry_run)
    if dry_run:
        assert fake.saved is None
    else:
        assert fake.saved is not None
        summary, vector = fake.saved
        assert "RAG" in summary and vector == [0.5, 0.5]
