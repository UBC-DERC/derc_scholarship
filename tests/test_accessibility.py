"""Accessibility gate: the site must pass WCAG 2.1 AA (axe-core via Playwright)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from derc_scholarship.a11y import run_axe, serve, write_reports  # scripts/ on pythonpath

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"

FIXTURE_WORDCLOUD = {
    "keywords": [
        {
            "slug": "dairy-cattle",
            "display_name": "dairy cattle",
            "paper_count": 2,
            "weight": 2,
            "publication_dois": ["10.1/a", "10.1/b"],
            "per_year": {"2023": 1, "2024": 1},
        },
    ]
}
FIXTURE_PUBS = {
    "10.1/a": {
        "title": "A",
        "year": 2024,
        "source": "J",
        "url": "https://ex/a",
        "authors": [{"name": "X"}],
    },
    "10.1/b": {
        "title": "B",
        "year": 2023,
        "source": "J",
        "url": "https://ex/b",
        "authors": [{"name": "Y"}],
    },
}


@pytest.fixture(scope="module")
def site_url(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    shutil.copytree(SITE, root, dirs_exist_ok=True)
    out = root / "data" / "output"
    out.mkdir(parents=True, exist_ok=True)
    (out / "wordcloud.json").write_text(json.dumps(FIXTURE_WORDCLOUD))
    (out / "publications.json").write_text(json.dumps(FIXTURE_PUBS))
    with serve(root) as url:
        yield url


@pytest.mark.a11y
def test_site_passes_wcag21aa(site_url):
    results = run_axe(site_url)
    write_reports(results, REPO / "reports")  # emit the artifact even on pass
    violations = results["violations"]
    assert not violations, "\n".join(f"{v['id']} ({v['impact']}): {v['help']}" for v in violations)
