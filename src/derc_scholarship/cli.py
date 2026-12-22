from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .biblioModels import Publication, fetch_works
from .initialize import InitConfig
from .publications import build_publications
from .wordcloud import build_wordcloud


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bibmodel", description="Build structured data for the DERC publication tool."
    )
    parser.add_argument("-i", "--init", default="init.yml", help="path to init.yml")
    parser.add_argument(
        "-o", "--out-dir", default="data/output", help="directory for the output JSON files"
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="max works per researcher (quick dry run)"
    )
    return parser


def _write(out_dir: Path, name: str, payload: Any) -> Path:
    path = out_dir / name
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    load_dotenv()
    email = os.environ.get("USER_EMAIL")
    apikey = os.environ.get("OPENALEX_KEY")
    if not email:
        raise SystemExit("Set USER_EMAIL in .env (OpenAlex polite pool).")
    if not apikey:
        raise SystemExit("Set OPENALEX_KEY in .env (the OpenAlex API key for paging result sets).")

    cfg = InitConfig.load(args.init)
    pubs: dict[str, Publication] = {}
    for researcher in cfg.researchers:
        for raw in fetch_works(researcher.id, cfg.openalex, email, apikey, limit=args.limit):
            pub = Publication.from_openalex(raw)
            pubs[pub.doi or pub.openalex_id] = pub  # dedupe co-authored works

    publications = list(pubs.values())
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wc = _write(
        out_dir, "wordcloud.json", {"keywords": build_wordcloud(publications, cfg.keywords)}
    )
    pl = _write(out_dir, "publications.json", build_publications(publications))
    print(f"{len(pubs)} publications -> {pl}; keywords -> {wc}")
    return 0
