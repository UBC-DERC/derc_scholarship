from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from .biblioModels import AuthorRef


class Transform(StrEnum):
    none = "none"
    sqrt = "sqrt"
    log10 = "log10"


class Researcher(BaseModel):
    """One focal researcher entry from init.yml."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    id: str
    name: str | None = None
    start_year: int | None = Field(default=None, alias="startYear")
    end_year: int | None = Field(default=None, alias="endYear")


class KeywordConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    cutoff: int = 1
    transform: Transform = Transform.none
    min_score: float | None = Field(default=None, ge=0.0, le=1.0, alias="minScore")


class InitConfig(BaseModel):
    """Validated contents of init.yml — the one file maintainers edit."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    version: str | float | None = None  # YAML reads 2026.12 as a float
    title: str | None = None
    author: str | None = None
    researchers: list[Researcher]
    keywords: KeywordConfig = KeywordConfig()
    openalex: str = Field(alias="OPENALEX")

    @classmethod
    def load(cls, path: str | Path) -> InitConfig:
        data: Any = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(data)

    def author_stubs(self) -> list[AuthorRef]:
        """Create id-only AuthorRef stubs for each focal researcher."""
        return [AuthorRef(openalexid=r.id) for r in self.researchers]
