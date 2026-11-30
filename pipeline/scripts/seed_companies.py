"""Seed the ``companies`` table and search settings from ``companies.yaml``.

The dashboard's Settings page owns both after the first seed, so by default this only adds boards
that are missing. ``--sync`` makes the table match the YAML exactly: it overwrites existing boards
(re-enabling any switched off in the dashboard) and marks boards not in the YAML inactive,
including boards added in the dashboard.

Also seeds the search settings (queries, locations, filters, watchlist) the first time; after
that the dashboard's Settings page owns them. ``--overwrite-settings`` replaces them with the
YAML values.

Usage (from /pipeline):  uv run python scripts/seed_companies.py [--sync] [--overwrite-settings]
"""

from __future__ import annotations

import argparse

from jobradar.companies_config import COMPANIES_FILE, load_companies_config
from jobradar.db import repo


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed companies and search settings.")
    parser.add_argument("--sync", action="store_true", help="make boards match the YAML exactly")
    parser.add_argument("--overwrite-settings", action="store_true")
    args = parser.parse_args()
    config = load_companies_config()
    companies = config.to_companies()
    upserted = repo.upsert_companies(companies, add_only=not args.sync)
    deactivated = repo.deactivate_companies_not_in(companies) if args.sync else 0
    active = repo.get_active_companies()
    print(f"Loaded {len(companies)} companies from {COMPANIES_FILE.name}")
    verb = "Upserted" if args.sync else "Added"
    print(f"{verb} {upserted}, deactivated {deactivated}, active now {len(active)}")
    written = repo.save_search_settings(
        config.search_settings().model_dump(), overwrite=args.overwrite_settings
    )
    print(
        "Search settings written from the YAML."
        if written
        else "Search settings already exist (edit them in the dashboard, or --overwrite-settings)."
    )


if __name__ == "__main__":
    main()
