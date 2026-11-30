"""Parse the owner's resume into the ``profile`` row.

PDF -> text -> strip PII (name, email, phone, address, URLs) -> hash. Gemini is called only when
the stripped text changed since the last upload (or with --force).

Usage (from /pipeline):
    uv run python scripts/upload_resume.py ../resume/my_resume.pdf --preview  # what Gemini sees
    uv run python scripts/upload_resume.py ../resume/my_resume.pdf
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from pypdf import PdfReader

from jobradar.config import get_settings
from jobradar.db import repo
from jobradar.embed.embedder import embed
from jobradar.llm.gemini_client import GeminiClient
from jobradar.resume.pii import strip_pii
from jobradar.resume.profile import build_profile, text_hash
from jobradar.tracing import flush_tracing, init_tracing


def extract_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--force", action="store_true", help="re-parse even if unchanged")
    parser.add_argument(
        "--preview", action="store_true", help="print the text Gemini would see, then exit"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    text = extract_text(args.pdf)
    if not text:
        print(f"No text could be extracted from {args.pdf} (scanned PDF?)", file=sys.stderr)
        return 1
    stripped = strip_pii(text)
    if args.preview:
        print(stripped)
        return 0

    existing = repo.get_profile()
    if existing and existing["raw_text_hash"] == text_hash(stripped) and not args.force:
        if not existing.get("resume_text"):
            repo.set_profile_resume_text(stripped)
            print("Resume unchanged; saved its PII-stripped text for tailoring (no Gemini call).")
            return 0
        print("Resume unchanged since the last upload; nothing to do (use --force to re-parse).")
        return 0

    settings = get_settings()
    init_tracing(settings)
    gemini = GeminiClient(settings, max_calls=4)  # 1 parse, with room for retries
    overrides = (existing or {}).get("overrides") or {}
    record = build_profile(text, gemini=gemini, embed=embed, overrides=overrides)
    repo.upsert_profile(
        raw_text_hash=record.raw_text_hash,
        parsed=record.parsed.model_dump(),
        summary_text=record.summary_text,
        embedding=record.embedding,
        prompt_version=record.prompt_version,
        resume_text=record.stripped_text,
    )
    flush_tracing()
    profile = record.parsed
    print(f"Profile saved ({record.prompt_version}, {gemini.calls} Gemini call(s)).")
    print(f"  seniority: {profile.seniority}, {profile.total_years:.1f} years")
    print(f"  target titles: {', '.join(profile.target_titles)}")
    print(f"  {len(profile.skills)} skills, domains: {', '.join(profile.domains)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
