"""CLI entry point: ``uv run python -m jobradar.main [--fetch-only | --dry-run]``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jobradar", description="Run the JobRadar pipeline.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--fetch-only",
        action="store_true",
        help="Fetch and store new jobs only; no LLM calls, no notifications.",
    )
    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Run the full pipeline without sending Telegram or writing matches.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    build_parser().parse_args(argv)
    # Pipeline stages are wired up in Phase 2 (fetch) and Phase 3 (graph).
    print("jobradar: pipeline not implemented yet (Phase 1 scaffold).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
