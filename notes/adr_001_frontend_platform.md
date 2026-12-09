# ADR-001: Front-end platform — Vue.js vs Flet

**Status:** Proposed
**Date:** 2026-12-09
**Deciders:** Simon Goring (+ future DERC maintainers)

> **Accuracy caveat:** Web search is unavailable in this session, and Flet moves
> quickly. The Flet specifics below reflect my knowledge as of early 2026 and
> should be **verified against current Flet docs** before committing — especially
> the static-publish command, its Pyodide package support, and whether a Flutter
> SDK is needed to build. Where I'm unsure I say so; the recommended spike (below)
> is the reliable way to settle it.

## Context

We're building a public, long-lived bibliometric tool with three views
(publication list, keyword word cloud, citation/co-author network). Fixed
constraints, already decided:

- **Static hosting on GitHub Pages** (no server at request time).
- **Maintainable by early-career grad students with low programming skill.**
- Team is **Python-first** (also R, JS). Data is cleaned by a Python build step
  into `papers.json` (see `data_model.md`).

The decision: what renders the three views in the browser. Candidates: **Vue.js**
(JavaScript) and **Flet** (Python). The build step that produces `papers.json` is
**framework-agnostic** — this decision does *not* block Phase 0 data work.

## Decision (proposed)

**Lead with Vue.js, but run a small Flet spike first to honor the Python
single-language appeal.** If the Flet spike clears three gates (bundle/load time,
word-cloud + graph feasibility in-browser, toolchain simplicity), switch to Flet.
Otherwise proceed with Vue. Don't commit either until the spike result is in.

## Options Considered

### Option A: Vue.js (static SPA, built with Vite)

| Dimension | Assessment |
|-----------|------------|
| Complexity | Medium — component model is clean; adds npm/node/Vite toolchain |
| Cost | Free; standard Pages deploy |
| Maturity for *this* target (static web) | **Very high** — this is exactly what it's for |
| Viz library support | **Excellent** — vis-network/D3/wordcloud2, etc. |
| Team familiarity | JS is secondary for the team; **second language** in the repo |
| Low-skill maintainability | High *for the web part*, but maintainers must context-switch Python↔JS; npm quirks + Pages base-path routing are the usual snags |

**Pros:** Purpose-built for interactive static sites; huge community so a stuck
student can Google almost anything; small, fast bundles; every view's viz need has
a mature library.
**Cons:** Introduces JavaScript + a bundler toolchain alongside the Python build
step — two languages, two mental models.

### Option B: Flet (Python, static web via Pyodide)

| Dimension | Assessment |
|-----------|------------|
| Complexity | Medium–High — one language, but the static/WASM path is the fiddly bit |
| Cost | Free |
| Maturity for *this* target (static web) | **Lower** — static/Pyodide is Flet's least-mature deployment mode (it shines at desktop/mobile and server-hosted web) |
| Viz library support | **Uncertain in-browser** — pandas runs under Pyodide, but word-cloud and network-graph libraries may lack Pyodide wheels; you could end up calling JS libs anyway |
| Team familiarity | **Best fit** — entire project stays in Python |
| Low-skill maintainability | High *if* it works — no JS to learn — but thinner community Q&A for the static path, and Flet's fast API churn fights long-term stability |

**Pros:** **One language across the whole project** (build step *and* UI) — a real
win for a Python-first team and the single biggest reason to want this; reactive
model comparable to Vue; nice widget set.
**Cons / risks specific to our constraints:**
1. **Static = Python-in-WASM (Pyodide).** The interpreter download is several MB,
   so **cold-load is slow** for a public page.
2. **In-browser library gaps.** Word cloud (#2) and network graph (#3) need
   libraries that run under Pyodide; if they don't exist, you implement on canvas
   or drop to JS — eroding the single-language benefit exactly where it mattered.
3. **Build toolchain.** `flet build web` historically needs the **Flutter SDK**
   installed (heavy for a low-skill maintainer and for CI); the older `flet
   publish` Pyodide path is lighter. **Verify which is current.**
4. **Thinner community** for the static-web path → harder to unstick a novice.
5. **API churn** across Flet versions works against a tool meant to sit untouched
   for long stretches.

## Trade-off Analysis

The core tension: **single-language maintainability (Flet)** vs **maturity and
community depth for a static public site (Vue)**.

- Our hardest constraint is a **static, public, low-maintenance** site. That is
  Vue's home turf and Flet's **weakest** deployment target. Choosing Flet means
  using its least-proven mode for the one thing the project most needs.
- The Python-single-language win is genuine — but it partly **evaporates at
  exactly the two hard views** (#2 word cloud, #3 graph) if Pyodide lacks the
  libraries and you fall back to JS/canvas anyway.
- For a novice maintainer, "lots of Stack Overflow answers" (Vue) can matter more
  day-to-day than "same language" (Flet).

This is why the recommendation isn't "Vue, full stop" — the Python appeal is worth
a cheap test — but the **burden of proof is on Flet** to clear the gates below.

## The de-risking spike (do this before committing)

Build **interface #1 only** (publication list reading `papers.json`) in Flet,
publish it as a **static** site, deploy to a throwaway Pages branch, and measure:

- **Gate 1 — Load:** cold-load time and total bundle size on a normal connection.
  Red flag if first paint is many seconds.
- **Gate 2 — Hard views:** can you render a **word cloud** and a **network graph**
  from Python running in the browser (real Pyodide-compatible libraries), or must
  you reach for JS? This is the decisive gate.
- **Gate 3 — Toolchain:** does the static build need the Flutter SDK, and can a
  low-skill maintainer (and GitHub Actions) run it in a few documented steps?

Pass all three → Flet, and the project stays pure Python. Fail any → Vue.
Either way, `papers.json` is unchanged, so **no Phase 0 work is wasted.**

## Consequences

- **Easier:** deciding on evidence instead of enthusiasm or caution; Phase 0 can
  start now regardless.
- **Harder:** the spike is a small upfront cost (a day or so) before UI work.
- **Revisit:** if Flet's static tooling matures notably, this ADR can be
  reopened; record the outcome by updating Status.

## Action Items

1. [ ] Verify current Flet static-publish workflow against official docs.
2. [ ] Build the interface-#1 Flet spike and deploy to a test Pages branch.
3. [ ] Record Gate 1–3 results here; set Status to **Accepted** with the winner.
4. [ ] If Flet fails a gate, scaffold the Vue + Vite + Pages baseline instead.
5. [ ] (Independent) Proceed with Phase 0 data foundation now — not blocked by this.
