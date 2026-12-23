import json
from pathlib import Path

import pytest

from derc_scholarship.biblioModels import (
    AuthorRef,
    Position,
    Publication,
    normalize_doi,
    strip_openalex_id,
)

FIXTURE_WORK = Path(__file__).parent / "fixtures" / "openalex_sample.json"
FIXTURE_AUTHOR = Path(__file__).parent / "fixtures" / "openalex_author_sample.json"


@pytest.fixture
def sample_work() -> dict:
    return json.loads(FIXTURE_WORK.read_text(encoding="utf-8"))


@pytest.fixture
def sample_author() -> dict:
    return json.loads(FIXTURE_AUTHOR.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "https://doi.org/10.7717/PeerJ.4375",
            "10.7717/peerj.4375",
        ),  # pulled from URL, lower-cased
        ("10.7717/peerj.4375", "10.7717/peerj.4375"),  # already bare
        ("10.1000/xyz123", "10.1000/xyz123"),  # realistic 4-digit prefix
        ("not a doi", None),  # non-DOI validates to None
        ("10x1234/abc", None),  # escaped dot: not a DOI
        (None, None),
        ("", None),
    ],
)
def test_normalize_doi(raw, expected):
    assert normalize_doi(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://openalex.org/W2741809807", "W2741809807"),
        ("W2741809807", "W2741809807"),
        (None, None),
    ],
)
def test_strip_openalex_id(raw, expected):
    assert strip_openalex_id(raw) == expected


def test_publication_from_sample(sample_work):
    pub = Publication.from_openalex(sample_work)
    assert pub.title.startswith("The state of OA")
    assert pub.publication_year == 2018
    assert pub.doi == "10.7717/peerj.4375"
    assert pub.openalex_id == "W2741809807"
    assert len(pub.authorships) == 9
    assert len(pub.keywords) == 11
    assert len(pub.referenced_works) == 42
    assert pub.counts_by_year[2018] == 76
    assert pub.source is not None
    assert pub.source.display_name == "PeerJ"


def test_first_authorship_fields(sample_work):
    first = Publication.from_openalex(sample_work).authorships[0]
    assert first.position is Position.first
    assert first.author.display_name == "Heather Piwowar"
    assert first.countries == ["CA"]  # belongs to the authorship, not zipped to a name


def test_unknown_fields_do_not_break_ingestion():
    pub = Publication.from_openalex(
        {
            "id": "https://openalex.org/W1",
            "title": "x",
            "publication_year": 2020,
            "a_brand_new_openalex_field": "ignored",
        }
    )
    assert pub.openalex_id == "W1"


def test_missing_doi_is_none():
    pub = Publication.from_openalex(
        {"id": "https://openalex.org/W1", "title": "x", "publication_year": 2020}
    )
    assert pub.doi is None


def test_authorref_from_sample(sample_author):
    auth: AuthorRef = AuthorRef.from_openalex(sample_author)
    assert auth.display_name == "M.A.G. von Keyserlingk"
