"""Data models shared by all job sources."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, computed_field

from jobradar.sources.common import dedupe_hash

JobSource = Literal["greenhouse", "lever", "ashby", "adzuna"]
BoardSource = Literal["greenhouse", "lever", "ashby"]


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

    @computed_field  # type: ignore[prop-decorator]
    @property
    def dedupe_hash(self) -> str:
        return dedupe_hash(self.company_name, self.title, self.location)


class Company(BaseModel):
    """A tracked ATS job board (a row of ``companies``)."""

    model_config = ConfigDict(frozen=True)

    name: str
    source: BoardSource
    board_token: str
    active: bool = True
