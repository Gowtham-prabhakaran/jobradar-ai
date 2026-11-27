from __future__ import annotations

import pytest

from jobradar.llm.prompts import PROMPTS_DIR, load_prompt


@pytest.mark.parametrize("name", ["parse_resume", "normalize_job", "rerank"])
def test_prompt_files_exist_and_version_is_filename_stem(name: str) -> None:
    prompt = load_prompt(name)
    assert prompt.version == f"{name}.v1"
    assert (PROMPTS_DIR / f"{prompt.version}.md").exists()


def test_render_substitutes_placeholders_and_keeps_json_braces() -> None:
    prompt = load_prompt("rerank")
    text = prompt.render(
        profile_json='{"skills": ["python"]}',
        requirements_json='{"must_have": []}',
        title="AI Engineer",
        company="Acme",
    )
    assert '{"skills": ["python"]}' in text and "AI Engineer" in text and "Acme" in text
    assert "$" not in text.replace("$$", "")


def test_render_rejects_missing_placeholder() -> None:
    with pytest.raises(KeyError):
        load_prompt("rerank").render(title="x")


def test_latest_version_wins(tmp_path: object) -> None:
    from pathlib import Path

    d = Path(str(tmp_path))
    (d / "demo.v1.md").write_text("one", encoding="utf-8")
    (d / "demo.v2.md").write_text("two", encoding="utf-8")
    (d / "demo.v10.md").write_text("ten", encoding="utf-8")
    assert load_prompt("demo", directory=d).version == "demo.v10"
