"""Typed loader for the repo-root ``companies.yaml``."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from jobradar.config import REPO_ROOT
from jobradar.sources.models import Company

COMPANIES_FILE = REPO_ROOT / "companies.yaml"


class CompaniesConfig(BaseModel):
    companies: list[Company]
    adzuna_queries: list[str] = Field(default_factory=list)
    adzuna_locations: list[str] = Field(default_factory=list)
    exclude_title_keywords: list[str] = Field(default_factory=list)
    allowed_locations: list[str] = Field(default_factory=list)


def load_companies_config(path: Path = COMPANIES_FILE) -> CompaniesConfig:
    with path.open(encoding="utf-8") as fh:
        return CompaniesConfig.model_validate(yaml.safe_load(fh))
