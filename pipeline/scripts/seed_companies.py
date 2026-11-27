"""Upsert ``companies.yaml`` into the ``companies`` table.

Boards removed from the YAML are marked inactive rather than deleted.

Usage (from /pipeline):  uv run python scripts/seed_companies.py
"""

from __future__ import annotations

from jobradar.companies_config import COMPANIES_FILE, load_companies_config
from jobradar.db import repo


def main() -> None:
    config = load_companies_config()
    companies = config.to_companies()
    upserted = repo.upsert_companies(companies)
    deactivated = repo.deactivate_companies_not_in(companies)
    active = repo.get_active_companies()
    print(f"Loaded {len(companies)} companies from {COMPANIES_FILE.name}")
    print(f"Upserted {upserted}, deactivated {deactivated}, active now {len(active)}")


if __name__ == "__main__":
    main()
