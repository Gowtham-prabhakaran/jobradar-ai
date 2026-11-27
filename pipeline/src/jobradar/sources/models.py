"""Data models shared by all job sources."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, computed_field

from jobradar.sources.common import dedupe_hash

JobSource = Literal[
    "greenhouse", "lever", "ashby", "adzuna", "remotive", "remoteok", "jooble", "workday"
]
# Boards fetched directly per company; "aggregator_only" companies have no public board and are
# only matched by name in aggregator results (see companies.yaml > aggregator_company_watchlist).
CompanySource = Literal["greenhouse", "lever", "ashby", "workday", "aggregator_only"]


class JobIn(BaseModel):
    """A job posting normalised from any source, ready to insert into ``jobs``."""

    model_config = ConfigDict(frozen=True)

    source: JobSource
    external_id: str
    company_name: str
    title: str
    location: str = ""
    remote: bool = False
    url: str
    description_text: str = ""
    posted_at: datetime | None = None
    is_watchlist: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def dedupe_hash(self) -> str:
        return dedupe_hash(self.company_name, self.title, self.location)


class Company(BaseModel):
    """A tracked company (a row of ``companies``).

    ``board_token`` is the board slug for Greenhouse/Lever/Ashby, ``tenant/wd_host/site`` for
    Workday, and a name slug for aggregator-only companies.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    source: CompanySource
    board_token: str
    active: bool = True

    def workday_parts(self) -> tuple[str, str, str]:
        """``(tenant, wd_host, site)`` for a Workday company."""
        tenant, wd_host, site = self.board_token.split("/")
        return tenant, wd_host, site
