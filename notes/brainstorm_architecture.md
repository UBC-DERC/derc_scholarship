# Brainstorm — Architecture & Approach

*Author: Claude (notes only) · Date: 2026-12-09 · Status: key decisions resolved (see log)*

> **Decision log (2026-12-09)**
> - **D1 — RESOLVED: static site on GitHub Pages.** Flask is off the table (it
>   can't deploy on Pages). Python stays as the offline build step.
> - **Interface #3 — RESOLVED: true citation network is in scope.** Citation
>   metadata (`cites` / `cited_by`) will be pulled from OpenAlex via a
>   **build-time** script, not the browser. See `data_model.md`.
> - **Data model — AGREED: three sources joined on DOI** (publications +
>   citations + annotations). The `Drop` flag moves into the annotations layer.
>   Full design in `data_model.md`.
> - **D4 — RESOLVED: retire the R scaffolding.** Simon will archive the existing
>   R work into an `archive/` folder himself.
> - **D2 — IN EVALUATION: Vue.js vs Flet.** Simon prefers a Python option (Flet)
>   if it fits; Vue is the fallback. Decided via ADR-001 + a spike —
>   see `adr_001_frontend_platform.md`. The vanilla-JS option is dropped.
> - Still open: **D3** (Pages folder vs mkdocs `/docs`), DOI canonical form,
>   pull cadence, and the ADR-001 spike outcome.

Goal restated: an interactive tool that explores DERC publications, **deployed on
GitHub Pages** and **maintainable by early-career grad students with low
programming skill**. Those two constraints should drive every choice below.

---

## 1. The decision that shapes everything: GitHub Pages is static hosting

GitHub Pages serves **static files only** — HTML, CSS, JS, JSON, images. It does
**not run a server process**. This has a direct consequence:

> **Flask cannot be *deployed* on GitHub Pages.** Flask is a Python web server; it
> needs a running backend (Render, Railway, PythonAnywhere, a VM…). That means an
> account, a deploy pipeline, secrets, uptime, and cost — ongoing server
> maintenance, which is exactly what "low programming skill, easy to maintain"
> rules out.

So the architecture that fits the brief is a **static site**: the data is cleaned
**once** into a small JSON file committed to the repo, and all three interfaces
render **in the browser** from that JSON. No server at request time.

This does **not** throw away Python. Python stays as the **offline build/clean
step** (it already suits the OpenAlex `openalexR`/pandas world and your tooling
preferences). The split is:

```
OpenAlex CSV  ──(Python build step, runs locally/CI)──►  data/output/papers.json
                                                              │
                                                              ▼
                                        static front-end on GitHub Pages
```

**D1 is resolved: static site on Pages.** The rest of this note follows that path.
"Data always updated" is handled by running the build on a schedule (see
`data_model.md` §4), not by a live server.

## 2. Front-end stack — a real trade-off for low-skill maintainers

If we go static (D1 = yes), the next choice is how to build the three views.

- **Option A — Vanilla JS + a few CDN libraries** (no build toolchain).
  A plain `index.html` per view (or one page + hash routing), data loaded with
  `fetch('papers.json')`, and small focused libraries loaded from a CDN
  (e.g. a table/filter lib, a word-cloud lib, a graph lib). *Pro:* nothing to
  install, no `npm`, no build — a student edits a file and refreshes. Easiest to
  maintain, easiest to deploy (the files *are* the site). *Con:* more manual
  wiring; less structure as it grows.

- **Option B — Vue (as named in the brief), built with Vite.**
  Nicer component structure and reactivity. *Con:* introduces `npm`, `node`, a
  `vite build` step, and a Pages deploy action that builds the bundle. That is a
  real toolchain for a low-skill maintainer to keep alive, and the common
  footgun (base-path/routing on Pages) bites every time. Worth it only if the UI
  grows well beyond three views.

**Recommendation:** start with **Option A (vanilla + CDN libs)**. It honors
"clean, legible, avoid complicated solutions" better than a bundler for a
three-view tool, and the whole thing stays debuggable by reading the page source.
Revisit Vue only if the UI outgrows it.

**Open decision D2.** Vanilla (recommended) vs Vue.

## 3. Proposed repo layout (additive — nothing here edits existing code)

```
data/
  openalex_papers.csv        # raw export (as-is)
  output/
    papers.json              # cleaned, UTF-8, web-ready  ← build step writes this
build/                       # Python cleaning/build step (you write this)
  build_dataset.py
  tests/
    test_build_dataset.py
docs/                        # the static site served by Pages (or /site)
  index.html                 # #1 publication list
  keywords.html              # #2 word cloud
  network.html               # #3 co-authorship graph
  js/  css/
notes/                       # ← my working area (these docs)
```

Serving the site from `/docs` on the default branch is the simplest Pages setup
(no build action needed for Option A). Note the existing `mkdocs.yaml` also wants
`/docs` for project documentation — **decide whether `/docs` is the app or the
mkdocs site** and separate them (e.g. app in `/site`, mkdocs in `/docs`) to avoid
a collision. *(Open decision D3.)*

## 4. Data pipeline (Python build step)

One script, `build/build_dataset.py`, turns the raw CSV into `papers.json`. It
implements the cleaning checklist from `data_audit.md`. Keep it a sequence of
small, individually testable pure functions:

```
load_raw(path)            -> DataFrame        # cp1252 in, drop empty col
apply_vetting(df)         -> DataFrame        # the `Drop` rule (define first!)
dedupe(df)                -> DataFrame        # on DOI
split_multivalue(df)      -> DataFrame        # pipe fields -> lists
to_records(df)            -> list[dict]       # web-ready, UTF-8
write_json(records, path) -> None
```

Each function does one thing, so each gets one small test. This is the
TDD-friendly shape and keeps the script legible for the next student.

## 5. Tooling & TDD (matches project standards)

- **`ruff`** for lint + format on the Python build step. Add a `ruff.toml` (or
  `[tool.ruff]` in `pyproject.toml`). Run `ruff check` and `ruff format --check`.
- **`ty`** for type checking the build step (type-annotate the functions above).
- **`pytest`** for the build tests, written **test-first**:
  1. write `test_load_raw_is_utf8_clean` → run, see it fail →
  2. write `load_raw` until it passes → refactor. Repeat per function.
- **Fixtures:** commit a tiny 5–10 row `build/tests/fixtures/sample_raw.csv`
  (with one mojibake row, one duplicate DOI, one `Drop=x` row, a ragged
  `Country`) so tests are fast and don't depend on the full 896-row file.
- **CI:** the current `.github/workflows/actions.yml` is **R-only** (lintr,
  roxygen2, `R CMD check`). A Python job needs adding — `ruff`, `ty`, `pytest`.
  Keeping both is fine (the repo is currently an R package skeleton from the
  copier template). *Open decision D4: does this stay a hybrid R+Python repo, or
  do we retire the R package scaffolding?*

## 6. Suggested phased roadmap

- **Phase 0 — Data foundation.** Stand up the three-source model
  (`data_model.md`): `pull_openalex.py` (Layers A+B), `annotations.csv` (Layer C,
  with the migrated `Drop` flag), and `build_dataset.py` + tests → `papers.json`.
  *Nothing visual yet, but everything downstream depends on it.*
- **Phase 1 — Interface #1 (publication list).** Static table reading
  `papers.json`, filters for year / author / source. Highest value, lowest risk.
- **Phase 2 — Interface #2 (keyword word cloud).** Click a keyword → filtered list
  (reuse Phase 1) + a per-year count chart. Data is ready today.
- **Phase 3 — Interface #3 (citation network).** Now in scope: internal citation
  edges from Layer B drive the graph (co-authorship can be a cheaper first cut if
  the citation pull isn't ready). Default to internal edges; external as opt-in.
- **Phase 4 (optional) — Automate.** Scheduled GitHub Action re-pulls A+B and
  rebuilds `papers.json`, leaving annotations untouched.

## 7. Open decisions (summary)

Resolved (see decision log at top): D1 (static site), interface #3 scope
(citation network, build-time pull), data model (three sources on DOI), `Drop`
flag (moves to annotations layer).

Still yours to make:

- **D2.** Vanilla JS + CDN (recommended) vs Vue + Vite.
- **D3.** Which folder Pages serves, and how to avoid the mkdocs `/docs` clash.
- **D4.** Hybrid R+Python repo, or retire the R scaffolding.
- **DOI.** Canonical normalized form for the join key (recommendation in
  `data_model.md` §2).
- **Cadence.** If we automate the pull, how often (weekly/monthly).
