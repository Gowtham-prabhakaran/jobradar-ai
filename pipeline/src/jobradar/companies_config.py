"""Typed loader for the repo-root ``companies.yaml``."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, Field, model_validator

from jobradar.config import REPO_ROOT
from jobradar.sources.models import Company, CompanySource

COMPANIES_FILE = REPO_ROOT / "companies.yaml"
_SLUG = re.compile(r"[^a-z0-9]+")


class CompanyEntry(BaseModel):
    """One ``companies:`` entry. Fields required depend on ``source``."""

    name: str
    source: CompanySource
    board_token: str | None = None  # greenhouse / lever / ashby
    tenant: str | None = None  # workday
    wd_host: str | None = None  # workday, e.g. "wd5"
    site: str | None = None  # workday
    active: bool = True

    @model_validator(mode="after")
    def _check_fields(self) -> Self:
        if self.source == "workday" and not (self.tenant and self.wd_host and self.site):
            raise ValueError(f"{self.name}: workday companies need tenant, wd_host and site")
        if self.source in ("greenhouse", "lever", "ashby") and not self.board_token:
            raise ValueError(f"{self.name}: {self.source} companies need board_token")
        return self

    def to_company(self) -> Company:
        if self.source == "workday":
            token = f"{self.tenant}/{self.wd_host}/{self.site}"
        elif self.source == "aggregator_only":
            token = _SLUG.sub("-", self.name.lower()).strip("-")
        else:
            token = self.board_token or ""
        return Company(name=self.name, source=self.source, board_token=token, active=self.active)


class CompaniesConfig(BaseModel):
    search_queries: list[str]
    locations: list[str]
    exclude_title_keywords: list[str] = Field(default_factory=list)
    allowed_locations: list[str] = Field(default_factory=list)
    remote_regions: list[str] = Field(default_factory=list)
    aggregator_company_watchlist: list[str] = Field(default_factory=list)
    companies: list[CompanyEntry]

    def to_companies(self) -> list[Company]:
        return [entry.to_company() for entry in self.companies]


def load_companies_config(path: Path = COMPANIES_FILE) -> CompaniesConfig:
    with path.open(encoding="utf-8") as fh:
        return CompaniesConfig.model_validate(yaml.safe_load(fh))
