# Data Audit — `data/openalex_papers.csv`

*Author: Claude (notes only) · Date: 2026-12-09 · Status: findings for review*

This note records what the OpenAlex export actually contains, the cleaning it
needs before it drives any interface, and which of the three planned views the
current file can and cannot support. Nothing here changes code — it is a
checklist for the cleaning/build step you will write.

> **Filename note:** the project brief referred to `data/open_alex.csv`, but the
> file on disk is `data/openalex_papers.csv`. Worth settling on one canonical
> name and referencing it consistently.

---

## 1. Shape

- **896 data rows**, 22 meaningful columns, plus one empty trailing column
  caused by a stray comma at the end of the header line.
- **Years 1984–2026** (42 distinct years) — enough span for the per-year trend
  graphs in interface #2.
- **DOI present on 895/896 rows** — a near-complete, stable key. Use DOI as the
  primary deduplication/identity key, not Title.

## 2. Encoding (fix first)

The file is **not UTF-8**. It decodes cleanly as **Windows-1252 (`cp1252`)**.
Several names are mojibaked where an en-dash was expected, e.g.
`Luc?Alain Giraldeau` should read `Luc‑Alain Giraldeau`.

- The cleaning step must read with `encoding="cp1252"` (or `latin-1`) and
  **re-save the cleaned output as UTF-8** so the web layer never sees this again.
- Add a test that asserts the *output* JSON/CSV round-trips as UTF-8 and contains
  no `?` or replacement characters in author names.

## 3. Multi-value fields use `|` as the separator

Pipe-delimited (split on `|` to get a list):

`Author`, `Author IDs`, `Keyword`, `Concept`, `Funder`, `Institution`, `Country`

Single-valued: `Field`, `Subfield`, `Topic`, `Domain`, `Year`, counts, `DOI`.

## 4. Integrity issues to handle explicitly

1. **`Author IDs` aligns with `Author` (good).** Both are pipe lists of the same
   length per row, so author name ↔ OpenAlex author ID is a safe join. There are
   **1,144 distinct author IDs** across the corpus.

2. **`Country` does NOT align with `Author`.** On **175 of 896 rows** the number
   of countries ≠ number of authors (e.g. 3 authors but 6 country codes). Country
   appears to be emitted per-affiliation (and duplicated), not per-author. **Do
   not zip `Author` with `Country` positionally** — it will mislabel people. Treat
   `Country` as a set describing the paper, not a per-author attribute.

3. **`Cites` and `Cited by` are integer counts, not lists of work IDs.** Samples:
   `Cites = 16, 25, 22 …`, `Cited by = 83, 31, 13 …`. This matters for interface
   #3 — see §6.

4. **`Drop` column is ambiguous and must be defined before any count is shown.**
   469 rows are flagged `x`, 427 are blank. More than half the corpus is flagged,
   so whether `x` means *exclude* or *keep* changes every number on the site. This
   likely ties to `data/raw/article_vetting.csv`. **Action: document the exact
   meaning**, then have the build step filter on it with a named, tested function.

5. **29 duplicate Titles.** Deduplicate on DOI (and fall back to normalized title
   for the one DOI-less row). Add a test that the cleaned set has unique DOIs.

6. **Empty trailing column** (`''` in the header). Drop it during cleaning.

## 5. What drives each planned interface

| Interface | Needs | In this file? |
|---|---|---|
| **#1 Publication list** (filter by year / author / source) | Year, Author, Field/Topic/Source, Title, DOI | **Yes — fully.** |
| **#2 Keyword word cloud** → papers / per-year counts | `Keyword` list + Year | **Yes — fully.** 3,158 distinct keywords, nicely skewed (top: *dairy cattle* 220, *animal welfare* 210, *Holstein cows* 157). Clean word-cloud material. |
| **#3 "Related publications" graph** | A relationship between papers | **Partially — see §6.** |

## 6. Interface #3 needs a decision (the one real scope question)

A graph "showing related publications" implies edges between papers. This file
gives us **counts** of citations, not the **identities** of cited works, so a true
citation/reference network **cannot be built from the current export.** Three
honest options:

- **(A) Co-authorship network** — edge = papers share an author ID. Fully
  supported now (1,144 author IDs). This is the most natural "research group"
  graph and matches the project's framing.
- **(B) Shared-keyword / shared-topic similarity** — edge = papers share ≥ N
  keywords or the same Topic. Fully supported now.
- **(C) True citation network** — requires re-pulling from OpenAlex with the
  `referenced_works` field included (the author already uses `openalexR`, so this
  is a one-field change to the query, re-run, re-export). Richest result, but a
  data-collection task, not something to fake from counts.

Recommendation for an early-career-maintained project: ship **(A)** first (clear,
honest, cheap), keep **(C)** as a documented "future data pull."

## 7. Cleaning checklist (for the build step you'll write)

- [ ] Read with `encoding="cp1252"`, write UTF-8.
- [ ] Drop the empty trailing column.
- [ ] Split pipe fields into lists; keep `Author`/`Author IDs` paired.
- [ ] Decide + apply the `Drop` filter via a named function.
- [ ] Deduplicate on DOI.
- [ ] Normalize Year to int; coerce count columns to int.
- [ ] Emit a small, documented UTF-8 artifact (JSON) for the web layer.
- [ ] Each step above gets a test (see the architecture note's TDD section).
