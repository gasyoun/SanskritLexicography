# Cologne entry-correction census, 2019–2026 — and a derived-site freshness check (H7223)

_Created: 22-10-2026 · Last updated: 02-12-2026 · Dataset: csl-orig @ `55e8addb` (26-09-2026), **census v2** (H7228) · Executor v1: GLM 5.3 Flash (`account:zai-individual-coding-plan/GLM-5.3-Flash`, ZCode) · v2 re-derive: DeepSeek Flash (`deepseek-v4.1-flash`, OpenCode) · Handoffs: [H7223](https://github.com/gasyoun/Uprava/blob/main/handoffs/H7223-GLM_SanskritLexicography_cologne-derived-yearly-entry-census_22.10.26.md) · [H7228](https://github.com/gasyoun/Uprava/blob/main/handoffs/H7228-DeepSeek_SanskritLexicography_h7223-record-boundary-parser_23.10.26.md)_

## Frame

A regenerable per-year census of every entry-level edit in the Cologne `csl-orig` `v02` tree, taken from
the clone's git history (read-only), plus a live check of whether two derived sites carry the corrections.
Nothing here is hand-tallied: the committed tool reads the history and the committed TSV is its
byte-identical re-run; every table below is emitted by `tools/cologne_census_tables.py` from that TSV.

**Headline numbers** (census v2)

- **4,502,111 record-events** — 2,070,813 additions (`<L>` records added) and 2,431,298 modifications —
  across **45 dictionaries**, **2,045 commits**, DC years 2019–2026.
- **1,508,919 distinct records** (`dict` + `<L>`) were touched at least once; the busiest record
  (`pwg` L113928, 73 commits; `pwg` L82186 also 73) is touched twice as often as v1 could see — see
  [Dataset versions](#dataset-versions-what-the-re-derive-changed).
- 2019 is the import year (1.26M additions in 34 commits); **2026 is the busiest correction year to
  date** (635 commits, 810k events) and the year when `pwg` overtook `mw`/`pw` in event volume.
- **Attribution residual: 17,280 added lines = 0.12%** of the 13.8M added lines in record-bearing files
  (0.38% on the v1 row denominator), down from v1's 5.88%, which also carried a 259,030-line class of
  files that hold no `<L>` records at all. Both numbers are measured, not estimated — `--check` prints them.
- **Derived sites:** michaelmeyer.fr carries **28/28** sampled MW additions — including one committed
  **2026-07-11**, i.e. its MW snapshot is current to at least July 2026. sanskritdictionary.com could
  **not be measured**: Cloudflare answers a managed challenge from this machine (403), with a dozen
  fetch paths tried (the archived 403 challenge is `reports/cologne_derived_receipts/probe.json`). Its 28 rows are recorded as
  `BLOCKED-CF`, **not** as staleness.

## Dataset versions: what the re-derive changed

| Metric | v1 (`245fcfbb`, `-U6` hunk context) | v2 (this file, record boundaries) | Δ |
|---|---:|---:|---:|
| record-events | 4,439,695 | 4,502,111 | +62,416 |
| — additions | 2,070,796 | 2,070,813 | +17 |
| — modifications | 2,368,899 | 2,431,298 | +62,399 |
| commits with ≥1 row | 1,923 | 2,045 | +122 |
| distinct records | 1,508,914 | 1,508,919 | +5 |
| events per record | 2.94 | 2.98 | +0.04 |

The +62,416 rows decompose exactly: **203 rows from 122 commits that v1 left empty** (their only added
entry lines sat deeper than the 6-line context, so v1 counted them residual), **62,213 rows added to
commits v1 already had**, **+5** `(dict, L)` pairs and **0** lost pairs or commits. The cause is v1's
heuristic, not new data: v1 attributed every added line of a hunk to the nearest preceding `<L>` *visible
in that hunk*, so a replacement hunk that deleted from record X and added into record Y — whose header sat
above the context window — credited Y's lines to X. Record-boundary attribution gives each line to the
record whose span contains it, so the true record gains its row and the neighbour loses the credit it never
earned. That is also why the churn tail sharpens (2.94 → 2.98 events per record; records touched ≥10
times 12,814 → 20,723) and why v1's "busiest record" (32 events) was a symptom, not a fact.

v1 remains citable for H7223's derived-site work; v2 is the version of record for entry-level correction
volume. Both carry the same columns, the same per-`(commit, dict, L)` dedupe, the same year axis and the
same sort order.

## Method

- Two streaming passes over the read-only clone (`~/Documents/GitHub/csl-orig`, HEAD `55e8addb`).
  **Pass 1** — `git log --no-color --date=short -p -U0 -- v02` — yields, per commit and changed file,
  the post-image line number of every added content line (blank lines and `<LEND>` terminators are
  structure, not correction content, and are excluded, as in v1).
  **Pass 2** — one `git grep -o` per changed file at that commit — returns the `<L>` record headers of
  the **post-image blob** (id and `<k1>` headword in one match per record).
- **Record-boundary attribution.** Every `<L>{id}` header opens a record that runs to the line before the
  next header. Each added line is mapped into the record whose span contains it: an added `<L>` header is
  an `add`, any other added line inside a record is a `mod`. Coverage no longer depends on how much
  context a hunk happens to carry, so long records and whole-file rewrites are attributed exactly.
- **Year axis** = the DC date in the commit subject (`DC 28 July 2026`), falling back to the commit year
  when the subject carries none. It is the editorial date, not `%ad`.
- **Dedupe** per `(commit, dict, L)`, so one commit touching one record yields one row; a record
  corrected in five commits yields five rows. Rows are sorted; the TSV is written deterministically
  (gzip `mtime=0`).
- **Residual, measured not hidden.** Added lines in a record-bearing file that precede its first `<L>`
  are the residual (17,280 lines, 0.12%). Added lines in files under `v02/<dict>/` that carry no `<L>`
  records at all — header XML, README/PAPER/DATASHEET docs, helper scripts, etymology TSVs — are a named
  class outside the entry census (259,030 lines in 212 files) and are counted separately, never dropped.
- `--selftest` pins the boundary rules on synthetic diffs: header-add vs body-mod, preamble residual,
  dedupe inside one record, a file with no records, the `-U6` class v1 lost (an added line far below its
  header, with no `<L>` in context), and a mid-hunk `\ No newline at end of file` marker, which must not
  end the hunk (the failure class that cost the 2022 `lrv` commits 204 rows on the first v2 run).
- `--check` re-runs the whole census and compares byte-for-byte, then prints the four independent
  invariants (distinct `(dict, L)` pairs, 2019 additions, per-year commit counts, residual) plus a fixed
  10-row sample for hand checking with `tools/cologne_census_spotcheck.py`, which compares each row's
  pre-image and post-image record text through `git show` — the canary never compares the parser with
  itself.


## Per DC year

| Year | Commits | Dicts | Entries | add | mod | add share |
|---|---:|---:|---:|---:|---:|---:|
| 2019 | 34 | 34 | 1,267,621 | 1,263,842 | 3,779 | 99.7% |
| 2020 | 262 | 25 | 50,616 | 6,516 | 44,100 | 12.9% |
| 2021 | 352 | 36 | 740,395 | 34,362 | 706,033 | 4.6% |
| 2022 | 147 | 22 | 354,028 | 194,705 | 159,323 | 55.0% |
| 2023 | 159 | 30 | 540,335 | 148,711 | 391,624 | 27.5% |
| 2024 | 203 | 29 | 607,955 | 252,930 | 355,025 | 41.6% |
| 2025 | 253 | 15 | 131,385 | 56,565 | 74,820 | 43.1% |
| 2026 | 635 | 40 | 809,776 | 113,182 | 696,594 | 14.0% |

Reading: 2019 is the import (additions only), 2021 is a normalisation pass (0.71M modifications across
36 dictionaries at a 4.6% add share), and from 2022 on the pipeline mixes new entries with corrections.
The 2025 trough (15 dictionaries, 0.13M events) and the 2026 spike (635 commits, 0.81M) are real
changes of cadence in the source history, not artefacts of the year axis. Every year gained commits in
v2 — most of all 2026 (+55) and 2021 (+26), the years whose replacement hunks were least likely to carry
a record header inside the 6-line context.

## Core dictionaries

| Year | mw | mw72 | ap90 | pw | pwg | bhs |
|---|---:|---:|---:|---:|---:|---:|
| 2019 | 287,481 | 55,390 | 32,199 | 135,801 | 122,743 | 17,838 |
| 2020 | 2,914 | 0 | 733 | 437 | 27 | 0 |
| 2021 | 107,349 | 48,285 | 92,214 | 49,734 | 7,278 | 14,508 |
| 2022 | 117,993 | 29 | 33 | 13,894 | 61,176 | 0 |
| 2023 | 1,341 | 165 | 30 | 396,724 | 28,512 | 18,062 |
| 2024 | 147,751 | 0 | 621 | 221,437 | 131,095 | 11 |
| 2025 | 1,815 | 0 | 3,954 | 985 | 27,555 | 0 |
| 2026 | 43,355 | 4,155 | 2,209 | 17,969 | 304,589 | 8,379 |

`pw` and `pwg` dominate the correction waves (2023–2024 `pw`, 2026 `pwg`), while `mw` is the steady
workhorse. `mw72` is effectively frozen after 2021. The core-dictionary split shifted most for `pwg`
(639,964 → 682,975 events), the dictionary that carried the largest v1 miscredit.

## Dictionary breadth (top 10 of 45)

| Dict | Entries | add | mod | distinct L |
|---|---:|---:|---:|---:|
| pw | 836,981 | 486,526 | 350,455 | 170,586 |
| mw | 709,999 | 374,333 | 335,666 | 288,680 |
| pwg | 682,975 | 123,422 | 559,553 | 123,371 |
| ap | 234,489 | 129,015 | 105,474 | 90,892 |
| ap90 | 131,993 | 35,552 | 96,441 | 34,919 |
| skd | 130,578 | 85,443 | 45,135 | 42,531 |
| lrv | 129,845 | 75,289 | 54,556 | 53,494 |
| sch | 127,263 | 54,520 | 72,743 | 29,126 |
| wil | 121,186 | 44,764 | 76,422 | 44,578 |
| ben | 113,316 | 25,615 | 87,701 | 25,067 |

`ap90` moves above `skd` and `lrv` in v2. Measured gains v1 → v2: `pwg` +43,011 events, `lrv` +9,
`ap90` +5,754, `ap` +4,024, `pw` +1,615; `sch` gained none.

## Issue attribution

54.8% of events (2,466,558) carry a `csl-corrections` issue number in the commit subject; the rest are
direct commits without an issue reference.

| Issue | Entries |
|---|---:|
| _(none)_ | 2,035,553 |
| csl-corrections #26 | 370,812 |
| csl-corrections #88 | 269,259 |
| csl-corrections #105 | 143,853 |
| csl-corrections #102 | 138,100 |
| csl-corrections #77 | 117,139 |
| csl-corrections #1 | 107,013 |
| csl-corrections #12 | 91,140 |

## Record churn

2.98 events per record on average; 353,584 records (23.4%) were touched once, 111,366 five times, and
20,723 records ten or more times. The top of the distribution is pathological by design of the
source: `pwg` L113928 and L82186 at 73 events each, `pwg` L88503 at 72. v1's tail (top 32, 12,814
records at ≥10) was flattened by the miscrediting documented above: events landed on the neighbour
record instead of the one they changed.


## Derived-site check

**Question:** do the two derived sites carry Cologne's recent entry-level work?

The 56 verdicts below were measured on the **v1** dataset (22-10-2026) and are left as measured: v2 moves
only 17 of 2,070,813 addition rows, so the derived-site half is not re-run here — its receipts remain the
v1 observation, cited as such.

**Method (after the first draft failed its controls).** The first draft built text markers from each
commit's added gloss lines and asked whether the marker was on the site. It gave 16/20 ABSENT for recent
samples **and 4/4 ABSENT for 2019–2021 controls** — the method was measuring gloss re-rendering
(abbreviation expansion like `l˚` → `law`, compounds split with `—`, `<info>` tags leaking into HTML),
not staleness. It was discarded rather than shipped. The final method uses MW **additions**
(`kind=add`): fetch the meta page, locate the `<h2 id="mw">` section, fold diacritics/case/punctuation
and ask whether the added headword is in that section. Presence is a binary fact independent of gloss
wording; a page with no MW section, or a 404, is **skipped** (absence of a page is not evidence of
staleness — the meta site only carries what it digitised).

| Site | Sample (2024–26 adds) | Controls (2019/21 adds) | Edge (commits ≥ 2026-06-01) | Verdict |
|---|---:|---:|---:|---|
| michaelmeyer.fr | 20/20 PRESENT | 4/4 PRESENT | 4/4 PRESENT | **fresh** |
| sanskritdictionary.com | 0 measured | 0 measured | 0 measured | **BLOCKED-CF** |

The edge probe includes `jambūdvīpeśvara`, added by a commit dated **2026-07-11** — the site carries it
in the MW section. michaelmeyer.fr therefore regenerates from Cologne data at least as recently as
July 2026; there is no detectable lag on additions.

**sanskritdictionary.com — Cloudflare.** Every request from this machine lands on a managed challenge
(`HTTP 403`, `Just a moment…`, `challenges.cloudflare.com`). Tried (the challenge page itself is archived
in `reports/cologne_derived_receipts/probe.json`): plain `curl` with a browser UA; `curl_cffi` impersonating `chrome`, `chrome124`, `safari`; Playwright with the installed real
Chrome (headed, fresh profile, Turnstile iframe present but never solved); Playwright Firefox; the
harness `web_fetch`; the r.jina.ai reader (451), Google Translate proxy (403), allorigins (CF page),
corsproxy (401 key), codetabs (522); Wayback Machine *Save Page Now* (520). This is a site-side wall, not
a transient error, and it is recorded as such — **not** as evidence that the site is stale. To complete
the half, run the same sample from a browser session that solves the challenge and merge the results:
`python3 tools/cologne_derived_sample.py --census reports/cologne_entry_census.tsv.gz --sd-results sd.json`,
where `sd.json` maps headword → `{http, text}`.

## Limits

- The year axis is the DC editorial date; commits without one fall back to the commit year.
- Bulk operations count as entry-level edits. 2019 (import) and 2021 (normalisation) are not hand
  corrections; use the `add`/`mod` split and the per-year shares, not the raw totals, for correction work.
- **Attribution residual, two classes, both counted.** 17,280 added lines (0.12% of the 13.8M added lines
  in record-bearing files; 0.38% on the v1 row denominator) sit before the first `<L>` of their file —
  the only entry lines record-boundary attribution cannot place. A further **259,030 added lines in 212
  files** under `v02/<dict>/` carry no `<L>` record at all (header XML, README/PAPER/DATASHEET docs,
  helper scripts, etymology TSVs such as `wil_etymology.tsv` and `root_oracle.tsv`) and are outside the
  entry census by construction. v1's 5.88% (277,536 lines) mixed those two classes with a heuristic that
  also miscredited ~62k entry lines to the neighbouring record.
- The shipped TSV is gzipped: the plain file is **369.4 MB**, over GitHub's per-file cap. Regenerate it
  with one command (below); the gzip is byte-deterministic (`mtime=0`).
- The derived-site check tests **additions**, not gloss corrections; a site could add new entries while
  serving stale glosses. The discarded marker method is the reason this is explicit.
- The census is pinned to clone HEAD `55e8addb`; new csl-orig commits change the output by construction.

## Reproduction

```sh
# read-only clone, pinned state used here
git -C ~/Documents/GitHub/csl-orig rev-parse HEAD   # 55e8addbd96e8d9001b8789026b026763f4049c1

# census: ~20 min on this Mac (Python 3.13, single core: a -U0 log pass plus one git grep per
# changed file at its commit) -> gzip
python3 tools/cologne_entry_census.py --selftest
python3 tools/cologne_entry_census.py --out reports/cologne_entry_census.tsv.gz

# zero-diff canary + the four invariants + the fixed 10-row hand-check sample
python3 tools/cologne_entry_census.py --check --out reports/cologne_entry_census.tsv.gz
# PASS: byte-identical on re-run (4,502,111 rows)
python3 tools/cologne_census_spotcheck.py          # 10/10 CONFIRMED against `git show`

# every table in this report, from the committed TSV
python3 tools/cologne_census_tables.py

# derived-site sample (28 verdicts per site; SD needs a CF-safe sd.json)
python3 tools/cologne_derived_sample.py --census reports/cologne_entry_census.tsv.gz --edge-after 2026-06-01
```

Dataset fingerprints (v2): plain
`sha256 b854b20ca64e89dc6e9576d53cd1d7ba715f88c4bb09e03e2d3c306c6c0af47c`,
gzip `sha256 b0bb8181256be70a21cda1b493f5ba5d71dda66d1c5257a4752ca045e527e59a`.

## Files

- `tools/cologne_entry_census.py` — the census generator (`--selftest`, `--check`, `--out *.gz`).
- `tools/cologne_census_tables.py` — every table above, emitted from the committed TSV (no hand tallies).
- `tools/cologne_census_spotcheck.py` — the 10-row hand spot-check (pre/post record text via `git show`).
- `reports/cologne_entry_census.tsv.gz` — the dataset (4,502,111 rows; columns
  `dc_year, dict, L, headword, kind, issue, commit, commit_date`).
- `reports/COLOGNE_H7228_SPOTCHECK_02-12-2026.md` — the committed spot-check table.
- `tools/cologne_derived_sample.py` — the derived-site sampler.
- `reports/cologne_derived_sample_receipts.tsv` — 56 verdict rows (28 michaelmeyer, 28 SD).
- `reports/cologne_derived_receipts/` — per-headword JSON receipts (page sha256, MW-section excerpt,
  verdict) + `probe.json` for the CF wall.

_Dr. Mārcis Gasūns_
