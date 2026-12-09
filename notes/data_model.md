# Data Model — three sources, one key (DOI)

*Author: Claude (notes only) · Date: 2026-12-09 · Status: agreed direction*

This records the data architecture decided on 2026-12-09: three separate files,
each with a clear owner and lifecycle, joined on **DOI** as the unique publication
key. This separation is the backbone of long-term maintainability — keep it.

---

## 1. The three layers

| Layer | File (suggested) | Source | Lifecycle | Owner |
|---|---|---|---|---|
| **A. Publications** | `data/raw/publications.csv` | OpenAlex API (authors' works) | **Regenerable** — re-pull any time | Script |
| **B. Citation links** | `data/raw/citations.csv` | OpenAlex API (`cites` / `cited_by`) | **Regenerable** — re-pull any time | Script |
| **C. Annotations** | `data/annotations.csv` | Humans (drop / highlight / notes) | **Curated — never auto-overwritten** | People |

The single most important rule that falls out of this:

> **A re-pull may freely overwrite A and B. It must NEVER overwrite C.**
> Annotations are hand-made and irreplaceable; the API data is disposable. The
> build step *reads* C and *joins* it on — it never writes it.

This is exactly why the `Drop` flag should move **out** of the publications CSV
(where a re-pull would wipe it) and **into** the annotations file keyed by DOI.

## 2. DOI as the join key — normalize it first

DOI is a good key, but only if it's normalized consistently across all three
files, or joins will silently miss. Agree on **one canonical form** and apply it
everywhere before joining. Recommended canonical form:

- lower-cased,
- strip the `https://doi.org/` (or `http://dx.doi.org/`) prefix → keep the bare
  `10.xxxx/...` form,
- trimmed of whitespace.

Edge cases to decide + test:
- **The 1 publication with no DOI** (from the audit): needs a fallback key or an
  explicit exclusion rule. Don't let it join to everything or nothing silently.
- Annotations referencing a DOI that isn't in the publications file (typo, or
  paper later removed) — the build should **warn**, not crash.

## 3. Layer B in detail (the citation graph source)

OpenAlex gives two directions:
- **`cites` / `referenced_works`** — works *this* paper cites (outgoing edges).
- **`cited_by`** — works that cite *this* paper (incoming edges).

For the "related publications" graph, the interesting distinction is:
- **Internal edges** — both endpoints are DERC publications (in Layer A). These
  are what make a meaningful *group* network and should drive interface #3.
- **External edges** — a DERC paper cites / is cited by something outside the
  corpus. Useful for influence counts, but a hairball if drawn as nodes. Suggest:
  store them, but let the graph view default to **internal edges only**, with
  external as an opt-in or an aggregate number.

A sensible `citations.csv` shape (long/edge-list form, easy to test and to load):

```
source_doi, target_doi, direction      # direction ∈ {cites, cited_by}
```

Deriving internal-vs-external is then just "is `target_doi` in Layer A?" — one
tested function.

## 4. Build-time pull vs dynamic (client-side) — build-time wins

You asked whether to fetch citation metadata dynamically or via a build script.
For a **static GitHub Pages site**, pull at **build time**, not in the browser:

- **Reproducible** — the site always matches a committed snapshot of the data.
- **No client-side rate limits / failures** — OpenAlex rate-limiting or downtime
  can't break a visitor's page load.
- **Fast pages** — the browser loads one local JSON, no live API round-trips.
- **Testable** — a build step can be unit-tested; live fetches in the browser
  can't, easily.
- **Low-skill friendly** — maintainers never touch API code to *view* the site.

"Data always updated" is still achievable: run the build on a schedule. A
**scheduled GitHub Action** (e.g. weekly `cron`) can re-run the pull, rebuild
`papers.json`, and commit it — annotations (Layer C) untouched. That gives
auto-fresh data with zero manual steps, and keeps the site itself static.

*(If you ever truly need on-demand freshness, that's the point where a small API
layer — not Flask-on-Pages — would be reconsidered. Not now.)*

## 5. How the layers become the web artifact

```
A publications.csv ─┐
B citations.csv ────┼──►  build_dataset.py  ──►  data/output/papers.json
C annotations.csv ──┘        (join on DOI)        (UTF-8, web-ready)
                                                   + optional edges.json for #3
```

`build_dataset.py` grows two steps beyond the audit's checklist:
- `load_citations()` → edge list, tag internal/external.
- `apply_annotations()` → join C on DOI (drop/highlight/notes become fields).

Each new step is one pure function with one test, same as the rest.

## 6. Pull script(s) — separate from the build

Keep the **API pull** and the **build/clean** as separate scripts:

- `build/pull_openalex.py` — hits OpenAlex, writes `publications.csv` +
  `citations.csv` (Layers A, B). Network-dependent, slower, run occasionally.
- `build/build_dataset.py` — pure local transform of A+B+C → JSON. Fast,
  deterministic, fully unit-tested, no network.

This split means the tested, deterministic part has **no network dependency**, so
tests stay fast and reliable, and a maintainer can rebuild the site from existing
CSVs without any API access at all.

## 7. Open points for this layer

- Confirm file names/locations above (or adjust).
- Confirm the `Drop` flag migrates from `openalex_papers.csv` into
  `annotations.csv`, keyed by normalized DOI, with its meaning documented there.
- Decide the canonical DOI form (recommendation in §2) and write it into the
  annotations file's own README so curators match it.
- Decide polling cadence if we automate the pull (weekly? monthly?).
