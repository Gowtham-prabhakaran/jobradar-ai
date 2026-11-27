from __future__ import annotations

import pytest

from jobradar.sources.models import JobIn
from jobradar.sources.watchlist import is_watchlisted, tag_watchlist, title_allowed

WATCHLIST = ["Infosys", "HCLTech", "HCL Technologies", "Accenture", "Deloitte", "Walmart"]


@pytest.mark.parametrize(
    "company",
    [
        "Infosys",
        "Infosys Limited",
        "INFOSYS LTD.",
        "HCL Technologies Ltd",
        "HCLTech",
        "HCL Tech",
        "Accenture Solutions Pvt Ltd",
        "Deloitte Touche Tohmatsu India LLP",
        "Walmart Global Tech India",
        "Infosy",  # small typo still matches
    ],
)
def test_watchlist_matches_company_variants(company: str) -> None:
    assert is_watchlisted(company, WATCHLIST)


@pytest.mark.parametrize(
    "company", ["Infoedge", "HCL", "Wipro", "Unknown", "", "Walmartian Ventures", "Deloittery"]
)
def test_watchlist_rejects_other_companies(company: str) -> None:
    assert not is_watchlisted(company, WATCHLIST)


def _job(source: str, company: str) -> JobIn:
    return JobIn(
        source=source,
        external_id=f"{source}-{company}",
        company_name=company,
        title="AI Engineer",
        url="https://example.com",
    )


def test_tag_watchlist_only_tags_aggregator_sources() -> None:
    jobs = [
        _job("jooble", "Infosys Limited"),
        _job("remotive", "Accenture"),
        _job("remoteok", "Wipro"),
        _job("workday", "Accenture"),
        _job("greenhouse", "Deloitte"),
    ]
    tagged = tag_watchlist(jobs, WATCHLIST)
    assert [j.is_watchlist for j in tagged] == [True, True, False, False, False]


def test_safe_error_never_contains_the_url() -> None:
    import httpx

    from jobradar.sources.http import safe_error

    request = httpx.Request("POST", "https://jooble.org/api/SECRET-KEY?app_key=SECRET2")
    status = httpx.HTTPStatusError("boom", request=request, response=httpx.Response(429))
    transport = httpx.ConnectError(f"failed {request.url}", request=request)
    for exc in (status, transport):
        message = safe_error(exc)
        assert "SECRET" not in message
    assert safe_error(status) == "HTTP 429"
    assert safe_error(transport) == "ConnectError"


@pytest.mark.parametrize(
    ("title", "allowed"),
    [
        ("AI Engineer", True),
        ("Director of AI", False),
        ("Senior Engineering MANAGER", False),
        ("Summer Intern - ML", False),
        ("Internal Tools Engineer", True),  # whole-word match: "intern" != "internal"
        ("Vice President, Data", False),
    ],
)
def test_title_allowed(title: str, allowed: bool) -> None:
    keywords = ["director", "principal", "vice president", "intern", "sales", "manager"]
    assert title_allowed(title, keywords) is allowed
