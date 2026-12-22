from __future__ import annotations

from typing import Any

from .biblioModels import Publication


def publication_key(pub: Publication) -> str:
    """Identity used across all outputs: DOI when present, else the OpenAlex id.

    build_wordcloud and the CLI dedupe use the same expression, so a keyword's
    publication_dois resolve directly into this map.
    """
    return pub.doi or pub.openalex_id


def build_publications(publications: list[Publication]) -> dict[str, dict[str, Any]]:
    """Map of publication key -> display record for the filterable list (interface #1).

    Keyed by DOI (OpenAlex id for the rare DOI-less paper) so the word cloud links in.
    """
    out: dict[str, dict[str, Any]] = {}
    for pub in publications:
        out[publication_key(pub)] = {
            "doi": pub.doi,
            "openalex_id": pub.openalex_id,
            "title": pub.title,
            "year": pub.publication_year,
            "date": pub.publication_date,
            "type": pub.type,
            "source": pub.source.display_name if pub.source else None,
            "authors": [
                {"id": a.author.openalexid, "name": a.author.display_name}
                for a in pub.authorships
            ],
            "topic": pub.primary_topic.display_name if pub.primary_topic else None,
            "field": pub.primary_topic.field if pub.primary_topic else None,
            "cited_by_count": pub.cited_by_count,
            "url": f"https://doi.org/{pub.doi}"
            if pub.doi
            else f"https://openalex.org/{pub.openalex_id}",
        }
    return out
