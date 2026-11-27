from __future__ import annotations

import pytest

from jobradar.graph.rules import passes_rules
from jobradar.scoring import final_score, parse_vector

EXCLUDE = ["director", "principal", "vice president", "intern", "sales", "manager"]
ALLOWED = ["chennai", "bengaluru", "bangalore", "hyderabad", "india", "remote"]


def test_final_score_formula() -> None:
    assert final_score(80, 0.6) == pytest.approx(0.7 * 80 + 30 * 0.6)
    assert final_score(100, 1.0) == pytest.approx(100)


def test_final_score_without_llm_score_uses_vector_only() -> None:
    assert final_score(None, 0.5) == pytest.approx(15.0)


@pytest.mark.parametrize(
    ("title", "location", "remote", "expected"),
    [
        ("AI Engineer", "Chennai, Tamil Nadu", False, True),
        ("AI Engineer", "Bengaluru-VTP, India", False, True),
        ("AI Engineer", "San Francisco", True, True),  # remote anywhere passes
        ("AI Engineer", "San Francisco", False, False),
        ("AI Engineer", "", False, False),
        ("Engineering Manager, AI", "Chennai", False, False),
        ("Summer Intern", "Remote", True, False),
        ("Internal Tools Engineer", "Hyderabad", False, True),
    ],
)
def test_passes_rules(title: str, location: str, remote: bool, expected: bool) -> None:
    assert passes_rules(title, location, remote, EXCLUDE, ALLOWED) is expected


def test_parse_vector_accepts_postgrest_string_and_list() -> None:
    assert parse_vector("[0.1,0.2,0.3]") == [0.1, 0.2, 0.3]
    assert parse_vector([0.1, 0.2]) == [0.1, 0.2]
    with pytest.raises(ValueError):
        parse_vector(None)
