"""Accessibility check + badge generator for the static site.

Runs axe-core (WCAG 2.1 AA) against the site via Playwright and writes:
  a11y.json        full axe results (inspection artifact)
  a11y-badge.json  Shields.io endpoint badge source (green pass / red fail)

Used two ways:
  * pytest imports run_axe() to gate merges (tests/test_accessibility.py)
  * deploy runs it as a CLI to publish the badge to Pages:
        uv run python scripts/check_a11y.py --serve site --out site
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import http.server
import json
import threading
from pathlib import Path
from typing import Any

from axe_playwright_python.sync_playwright import Axe  # verify package + .run API
from playwright.sync_api import sync_playwright

WCAG_21_AA = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]


@contextlib.contextmanager
def serve(directory: str | Path):
    """Serve `directory` on an ephemeral localhost port; yield its base URL."""
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()


def run_axe(url: str, tags: list[str] = WCAG_21_AA) -> dict[str, Any]:
    """Load `url`, run axe-core restricted to `tags`, return the raw results dict."""
    options = {"runOnly": {"type": "tag", "values": tags}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        results = Axe().run(page, options=options)
        browser.close()
    return results.response


def to_badge(results: dict[str, Any]) -> dict[str, Any]:
    """Build a Shields.io endpoint-badge payload from axe results."""
    n = len(results.get("violations", []))
    ok = n == 0
    return {
        "schemaVersion": 1,
        "label": "accessibility",
        "message": "WCAG 2.1 AA" if ok else f"{n} violation{'' if n == 1 else 's'}",
        "color": "brightgreen" if ok else "red",
    }


def write_reports(results: dict[str, Any], out_dir: str | Path) -> int:
    """Write a11y.json + a11y-badge.json; return the violation count."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "a11y.json").write_text(json.dumps(results, indent=2))
    (out / "a11y-badge.json").write_text(json.dumps(to_badge(results), indent=2))
    return len(results.get("violations", []))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="WCAG 2.1 AA check + badge JSON.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--serve", metavar="DIR", help="serve this dir, test its index")
    src.add_argument("--url", help="test an already-running URL")
    ap.add_argument("--out", default=".", help="directory for the JSON outputs")
    args = ap.parse_args(argv)

    if args.serve:
        with serve(args.serve) as url:
            results = run_axe(url)
    else:
        results = run_axe(args.url)

    n = write_reports(results, args.out)
    print(f"accessibility: {'PASS' if n == 0 else f'{n} violation(s)'} (WCAG 2.1 AA)")
    return 1 if n else 0


if __name__ == "__main__":
    raise SystemExit(main())
