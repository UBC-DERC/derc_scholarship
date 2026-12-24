from __future__ import annotations

import re
from collections.abc import Callable
from enum import StrEnum
from typing import Annotated, Any

import requests
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

DOIREGEX = r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+[A-Za-z0-9]"


def _get_json(url, params, *, timeout=30.0):
    response = requests.get(url, params=params, timeout=timeout)
    if not response.ok:
        print(response.status_code, response.headers.get("WWW-Authenticate"))
        print(response.text[:500])  # JSON error = OpenAlex; HTML/login = proxy/WAF
    response.raise_for_status()
    return response.json()


def strip_openalex_id(value: str | None) -> str | None:
    """Obtain raw OpenAlex ID from URLs

    Args:
        value (str | None): A URL coming from an OpenAlex field.

    Returns:
        str | None: A bare OpenAlex ID (e.g., W2741809807)
    """
    if value is None:
        return None
    return value.rsplit("/", 1)[-1]


def normalize_doi(value: str | None) -> str | None:
    """Canonical DOI: lower-cased, no scheme/host, bare '10.xxxx/...'. None stays None."""
    if value is None:
        return None
    text: str = value.strip().lower()
    doi: re.Match[str] | None = re.search(DOIREGEX, text)
    if doi:
        return doi.group(0)
    else:
        return None


OpenAlexId = Annotated[str, BeforeValidator(strip_openalex_id)]
Doi = Annotated[str | None, BeforeValidator(normalize_doi)]


def fetch_author(
    author_id: str, base_url: str, email: str, apikey: str, *, timeout: float = 10.0
) -> dict[str, Any]:
    """Fetch one OpenAlex author entity. The ONLY network-touching function.

    `email` enters OpenAlex's polite pool via the `mailto` param.
    """
    url = f"{base_url.rstrip('/')}/authors/{strip_openalex_id(author_id)}"
    response = requests.get(url, params={"mailto": email, "api_key": apikey}, timeout=timeout)
    response.raise_for_status()
    return response.json()


def fetch_works(
    author_id: str,
    base_url: str,
    email: str,
    apikey: str,
    *,
    per_page: int = 200,
    limit: int | None = None,
    fetch_page: Callable[..., dict[str, Any]] = _get_json,
) -> list[dict[str, Any]]:
    """All works for one author, via OpenAlex cursor pagination.

    Uses cursor paging (not page=, which caps at 10k). `fetch_page` is injectable
    so tests supply canned pages with no network. `limit` caps results (handy for
    a quick dry run).
    """
    aid = strip_openalex_id(author_id)
    url = f"{base_url.rstrip('/')}/works"
    results: list[dict[str, Any]] = []
    cursor: str | None = "*"
    while cursor:
        page = fetch_page(
            url,
            {
                "filter": f"author.id:{aid}",
                "per-page": per_page,
                "cursor": cursor,
                "mailto": email,
                "api_key": apikey,
            },
        )
        results.extend(page.get("results", []))
        if limit is not None and len(results) >= limit:
            return results[:limit]
        cursor = (page.get("meta") or {}).get("next_cursor")
    return results


class Position(StrEnum):
    """Author's position in a publication.

    Args:
        StrEnum (str): One of ``first``, ``middle``, ``last``.
    """

    first = "first"
    middle = "middle"
    last = "last"


class Institution(BaseModel):
    """Institution metadata for Authors; these are derived from OpenAlex ID through RoR."""

    model_config = ConfigDict(extra="ignore")
    id: OpenAlexId | None = None
    display_name: str
    country_code: str | None = None
    type: str | None = None


class AuthorRef(BaseModel):
    """Lightweight author as it appears inline on a paper (every co-author has one)."""

    model_config = ConfigDict(extra="ignore")
    openalexid: OpenAlexId | None = None
    display_name: str | None = None
    orcid: str | None = None

    @classmethod
    def from_openalex(cls, raw: dict[str, Any]) -> AuthorRef:
        return cls(openalexid=raw["id"], display_name=raw["display_name"], orcid=raw["orcid"])

    def hydrate(
        self,
        base_url: str,
        email: str,
        *,
        fetch: Callable[..., dict[str, Any]] = fetch_author,
    ) -> Author:
        """Fetch the OpenAlex author entity and return a full Author profile."""
        if self.openalexid is None:
            raise ValueError("cannot hydrate an AuthorRef without an openalexid")
        return Author.from_openalex_author(fetch(self.openalexid, base_url, email))


class Authorship(BaseModel):
    """One author's role on a particular publication. Countries/institutions are per
    affiliation here."""

    model_config = ConfigDict(extra="ignore")
    author: AuthorRef
    position: Position
    institutions: list[Institution] = Field(default_factory=list)
    countries: list[str] = Field(default_factory=list)

    @classmethod
    def from_openalex(cls, raw: dict[str, Any]) -> Authorship:
        author = raw["author"]
        return cls(
            author=AuthorRef(
                openalexid=author["id"],
                display_name=author["display_name"],
                orcid=author.get("orcid"),
            ),
            position=Position(raw["author_position"]),
            institutions=[
                Institution(
                    id=inst.get("id"),
                    display_name=inst["display_name"],
                    country_code=inst.get("country_code"),
                    type=inst.get("type"),
                )
                for inst in raw.get("institutions", [])
            ],
            countries=list(raw.get("countries", [])),
        )


class Source(BaseModel):
    """Publication venue (journal / repository) — drives 'filter by source'."""

    model_config = ConfigDict(extra="ignore")
    id: OpenAlexId | None = None
    display_name: str
    type: str | None = None


class YearCount(BaseModel):
    """One year of an author's output (author counts_by_year carries works + citations)."""

    model_config = ConfigDict(extra="ignore")
    year: int
    works_count: int = 0
    cited_by_count: int = 0


class Author(BaseModel):
    """Enriched profile for a FOCAL author, hydrated from the OpenAlex author entity."""

    model_config = ConfigDict(extra="ignore")
    openalexid: OpenAlexId
    display_name: str
    orcid: str | None = None
    works_count: int = 0
    cited_by_count: int = 0
    h_index: int | None = None
    i10_index: int | None = None
    two_year_mean_citedness: float | None = None
    last_known_institution: Institution | None = None
    counts_by_year: list[YearCount] = Field(default_factory=list)
    works_api_url: str | None = None  # the hook to pull this author's publications

    @classmethod
    def from_openalex_author(cls, raw: dict[str, Any]) -> Author:
        """Pure parse of an OpenAlex author entity. No network; test against a fixture."""
        institutions: list[dict[str, Any]] = raw.get("last_known_institutions") or []
        return cls(
            openalexid=raw["id"],
            display_name=raw.get("display_name", ""),
            orcid=raw.get("orcid"),
            works_count=raw.get("works_count", 0),
            cited_by_count=raw.get("cited_by_count", 0),
            last_known_institution=Institution(
                id=institutions[0].get("id"),
                display_name=institutions[0]["display_name"],
                country_code=institutions[0].get("country_code"),
                type=institutions[0].get("type"),
            )
            if institutions
            else None,
            counts_by_year=[
                YearCount(
                    year=c["year"],
                    works_count=c.get("works_count", 0),
                    cited_by_count=c.get("cited_by_count", 0),
                )
                for c in raw.get("counts_by_year", [])
            ],
            works_api_url=raw.get("works_api_url"),
        )


class Topic(BaseModel):
    """Topic + its hierarchy (the CSV's Field/Subfield/Domain columns)."""

    model_config = ConfigDict(extra="ignore")
    id: OpenAlexId | None = None
    display_name: str
    subfield: str | None = None
    field: str | None = None
    domain: str | None = None

    @classmethod
    def from_openalex(cls, raw: dict[str, Any]) -> Topic:
        def name(key: str) -> str | None:
            return (raw.get(key) or {}).get("display_name")

        return cls(
            id=raw.get("id"),
            display_name=raw.get("display_name", ""),
            subfield=name("subfield"),
            field=name("field"),
            domain=name("domain"),
        )


class KeywordRef(BaseModel):
    """A model-generated keyword on one publication; `score` is the prediction score."""

    model_config = ConfigDict(extra="ignore")
    slug: str
    display_name: str
    score: float | None = None

    @classmethod
    def from_openalex(cls, raw: dict[str, Any]) -> KeywordRef:
        return cls(
            slug=raw["id"].rsplit("/", 1)[-1],
            display_name=raw["display_name"],
            score=raw.get("score"),
        )


class Publication(BaseModel):
    model_config = ConfigDict(extra="ignore")
    openalex_id: OpenAlexId
    doi: Doi = None
    title: str
    publication_year: int
    publication_date: str | None = None
    type: str | None = None
    source: Source | None = None
    authorships: list[Authorship] = Field(default_factory=list)
    primary_topic: Topic | None = None
    keywords: list[KeywordRef] = Field(default_factory=list)
    cited_by_count: int = 0
    referenced_works: list[str] = Field(default_factory=list)
    counts_by_year: dict[int, int] = Field(default_factory=dict)

    @classmethod
    def from_openalex(cls, raw: dict[str, Any]) -> Publication:
        """The ONE place that knows OpenAlex's shape. Keep all key-mapping here."""
        src = (raw.get("primary_location") or {}).get("source") or {}
        topic = raw.get("primary_topic")
        return cls(
            openalex_id=raw["id"],
            doi=raw.get("doi"),
            title=raw.get("title") or raw.get("display_name") or "",
            publication_year=raw["publication_year"],
            publication_date=raw.get("publication_date"),
            type=raw.get("type"),
            source=Source(
                id=src.get("id"),
                display_name=src.get("display_name", ""),
                type=src.get("type"),
            )
            if src
            else None,
            authorships=[Authorship.from_openalex(a) for a in raw.get("authorships", [])],
            primary_topic=Topic.from_openalex(topic) if topic else None,
            keywords=[KeywordRef.from_openalex(k) for k in raw.get("keywords", [])],
            cited_by_count=raw.get("cited_by_count", 0),
            referenced_works=[w.rsplit("/", 1)[-1] for w in raw.get("referenced_works", [])],
            counts_by_year={c["year"]: c["cited_by_count"] for c in raw.get("counts_by_year", [])},
        )
