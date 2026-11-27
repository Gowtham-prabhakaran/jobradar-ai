from __future__ import annotations

import pytest

from jobradar.resume.pii import strip_pii

# Synthetic resume — no real person's data.
RESUME = """Priya Ramanathan
Email: priya.r@example.com | Phone: +91 98765 43210 | Alt: 044-2345-6789
Flat 4B, 12 Lake View Road, Anna Nagar, Chennai 600040
github.com/priya-ml · https://www.linkedin.com/in/priya-r · https://priya.dev/portfolio

Experience
AI Engineer, Acme Analytics (2021 - 2024)
- Built RAG pipelines in Python serving 10,000 users; cut latency 35%.
- Worked in the banking sector on fraud models.
Priya led a team of 4 engineers.
"""


@pytest.fixture
def cleaned() -> str:
    return strip_pii(RESUME)


def test_removes_email(cleaned: str) -> None:
    assert "priya.r@example.com" not in cleaned
    assert "[EMAIL]" in cleaned


@pytest.mark.parametrize(
    "phone",
    ["+91 98765 43210", "+91-9876543210", "09876543210", "9876543210", "(+91) 98765-43210"],
)
def test_removes_indian_phone_formats(phone: str) -> None:
    out = strip_pii(f"Contact {phone} anytime")
    assert not any(ch.isdigit() for ch in out), out
    assert "[PHONE]" in out


def test_removes_landline_and_keeps_years_and_numbers(cleaned: str) -> None:
    assert "044-2345-6789" not in cleaned
    assert "2021 - 2024" in cleaned
    assert "10,000 users" in cleaned and "35%" in cleaned


def test_removes_address_line(cleaned: str) -> None:
    assert "Lake View Road" not in cleaned and "600040" not in cleaned
    assert "[ADDRESS]" in cleaned
    # "sector" without a number is ordinary text, not an address.
    assert "banking sector" in cleaned


def test_keeps_github_and_linkedin_handles_when_name_is_kept() -> None:
    out = strip_pii(RESUME, remove_name=False)
    assert "github.com/priya-ml" in out
    assert "linkedin.com/in/priya-r" in out
    assert "priya.dev" not in out
    assert "[URL]" in out


def test_profile_handles_are_masked_when_name_is_removed(cleaned: str) -> None:
    # Handles usually contain the name, so they are reduced to markers.
    assert "priya" not in cleaned.lower()
    assert "[GITHUB_PROFILE]" in cleaned and "[LINKEDIN_PROFILE]" in cleaned
    assert "priya.dev" not in cleaned


def test_removes_name_from_first_line_and_later_mentions(cleaned: str) -> None:
    assert "Priya Ramanathan" not in cleaned
    assert "Priya led" not in cleaned
    assert cleaned.splitlines()[0] == "[NAME]"


def test_name_is_not_taken_from_a_non_name_first_line() -> None:
    out = strip_pii("Curriculum Vitae 2024\nPython developer with 3 years of experience")
    assert "Curriculum Vitae 2024" in out
    assert "[NAME]" not in out


def test_name_found_in_first_three_lines_when_pdf_order_differs() -> None:
    # PDF text extraction often puts a contact line before the name.
    text = "Chennai India | Open-to work | 98765 43210\nPRIYA RAMANATHAN\nAI ENGINEER | ML\nSkills"
    out = strip_pii(text)
    assert "PRIYA" not in out and "RAMANATHAN" not in out
    assert out.splitlines()[1] == "[NAME]"


def test_section_headings_are_never_taken_as_a_name() -> None:
    text = "PROFESSIONAL SUMMARY\nBuilt RAG systems; professional summary writer"
    out = strip_pii(text)
    assert "[NAME]" not in out
    assert out == text


def test_keep_name_option() -> None:
    out = strip_pii(RESUME, remove_name=False)
    assert out.splitlines()[0] == "Priya Ramanathan"
