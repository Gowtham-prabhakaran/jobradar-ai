from __future__ import annotations

import pytest
from pydantic import ValidationError

from jobradar.companies_config import CompanyEntry, load_companies_config


def test_companies_yaml_is_valid() -> None:
    config = load_companies_config()
    companies = config.to_companies()

    keys = [(c.source, c.board_token) for c in companies]
    assert len(keys) == len(set(keys)), "duplicate company in companies.yaml"
    assert config.search_queries == [
        "AI engineer",
        "GenAI developer",
        "LLM engineer",
        "machine learning engineer",
        "data scientist GenAI",
    ]
    assert config.locations == ["Chennai", "Bengaluru", "Hyderabad", "Remote"]
    assert config.exclude_title_keywords == [
        "director",
        "principal",
        "vice president",
        "intern",
        "sales",
        "manager",
        "account executive",
        "client partner",
        "people partner",
        "recruiter",
        "consultant",
        "lead generation",
    ]
    assert {"Infosys", "HCLTech", "Walmart"} <= set(config.aggregator_company_watchlist)

    by_name = {c.name: c for c in companies}
    assert by_name["Accenture"].board_token == "accenture/wd103/AccentureCareers"
    for name in ("Infosys", "HCLTech", "Deloitte", "Walmart Global Tech"):
        assert by_name[name].source == "aggregator_only"


def test_workday_entry_requires_tenant_host_and_site() -> None:
    with pytest.raises(ValidationError, match="tenant, wd_host and site"):
        CompanyEntry(name="X", source="workday", tenant="x")


def test_board_entry_requires_token() -> None:
    with pytest.raises(ValidationError, match="board_token"):
        CompanyEntry(name="X", source="lever")


def test_aggregator_only_token_is_name_slug() -> None:
    entry = CompanyEntry(name="Walmart Global Tech", source="aggregator_only")
    assert entry.to_company().board_token == "walmart-global-tech"


def test_default_vector_threshold_is_calibrated() -> None:
    from jobradar.config import Settings

    assert Settings.model_fields["vector_min_similarity"].default == 0.68


@pytest.mark.parametrize(
    ("location", "expected"),
    [
        ("Singapore", True),
        ("Kuala Lumpur, Malaysia", True),
        ("Dubai - United Arab Emirates", True),
        ("Abu Dhabi, UAE", True),
        ("Bengaluru, India", True),
        ("London, United Kingdom", False),
        ("Sydney, Australia", False),
    ],
)
def test_configured_locations_cover_india_singapore_malaysia_and_uae(
    location: str, expected: bool
) -> None:
    from jobradar.graph.rules import passes_rules

    config = load_companies_config()
    assert (
        passes_rules(
            "Software Engineer",
            location,
            False,
            config.exclude_title_keywords,
            config.allowed_locations,
            config.remote_regions,
        )
        is expected
    )
