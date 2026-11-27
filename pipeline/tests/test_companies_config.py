from __future__ import annotations

from jobradar.companies_config import load_companies_config


def test_companies_yaml_is_valid_and_within_plan_bounds() -> None:
    config = load_companies_config()

    assert 20 <= len(config.companies) <= 30
    keys = [(c.source, c.board_token) for c in config.companies]
    assert len(keys) == len(set(keys)), "duplicate board in companies.yaml"
    assert set(config.adzuna_queries) == {
        "AI engineer",
        "LLM engineer",
        "GenAI developer",
        "machine learning engineer",
    }
    assert set(config.adzuna_locations) == {"Chennai", "Bengaluru", "remote"}
    assert "intern" in config.exclude_title_keywords
