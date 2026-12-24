from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .biblioModels import Publication
from .initialize import KeywordConfig
from .scale import scale


def build_wordcloud(
    publications: list[Publication], keywords: KeywordConfig
) -> list[dict[str, Any]]:
    """Aggregate publication keywords into word-cloud records.

    - keeps only KeywordRefs scoring >= keywords.min_score (when set),
    - counts distinct papers per keyword (paper_count) and per year,
    - drops keywords below keywords.cutoff,
    - sizes each term with scale(paper_count, keywords.transform).
    Returns records sorted most-frequent first.
    """
    dois: dict[str, set[str]] = defaultdict(set)
    per_year: dict[str, Counter[int]] = defaultdict(Counter)
    names: dict[str, str] = {}

    for pub in publications:
        key = pub.doi or pub.openalex_id
        for kw in pub.keywords:
            if keywords.min_score is not None:
                if kw.score is None or kw.score < keywords.min_score:
                    continue
            if key in dois[kw.slug]:
                continue  # one paper counts once per keyword
            dois[kw.slug].add(key)
            per_year[kw.slug][pub.publication_year] += 1
            names[kw.slug] = kw.display_name

    records: list[dict[str, Any]] = []
    for slug, paper_dois in dois.items():
        count = len(paper_dois)
        if count < keywords.cutoff:
            continue
        records.append(
            {
                "slug": slug,
                "display_name": names[slug],
                "paper_count": count,
                "weight": scale(count, keywords.transform),
                "per_year": dict(sorted(per_year[slug].items())),
                "publication_dois": sorted(paper_dois),
            }
        )
    records.sort(key=lambda r: (-r["paper_count"], r["slug"]))
    return records
