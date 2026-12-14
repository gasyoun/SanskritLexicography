# cologne-census-check — the scheduled `--check` canary for the Cologne entry census (H8772)

_Created: 02-12-2026 · Last updated: 02-12-2026_

_Dr. Mārcis Gasūns_

**Handoff:** [H8772](https://github.com/gasyoun/Uprava/blob/main/handoffs/H8772-DeepSeek_SanskritLexicography_cologne-census-check-canary_02.12.26.md) · executor DeepSeek v4.1 Flash (`ollama-cloud/deepseek-v4.1-flash`), launch box Mac.

## Why this lane exists

[H7228](https://github.com/gasyoun/Uprava/blob/main/handoffs/H7228-OxAlpha_SanskritLexicography_cologne-entry-census-v2_01.12.26.md) shipped the Cologne entry census v2: record-boundary attribution instead of a `-U6` hunk heuristic, **4,502,111 rows**, entry residual 0.12 %, and a `--check` re-run that is byte-identical against the csl-orig clone pinned at `55e8add`. Determinism is real — but it was proven only when a human typed it. A silent parser regression or a wrong clone state would surface as a wrong number in a dataset that other documents already cite. This lane makes the proof happen unattended, weekly, and makes the ABSENCE of the proof a page of its own.

## Two failure classes, deliberately separated

| Class | Who looks | What it means |
|---|---|---|
| **A tick fired and did not pass** | `run` (the lane itself) | the parser drifted, the report moved, or the pin constants went stale → `🔴 H8772 … FAILED` page with the reason and the receipt path |
| **A scheduled window passed WITHOUT a tick** | `deadman` (its own label) | launchd dropped the lane, the plist was booted out, or the lake is gone → `⚫ H8772 … SILENT` page, quoting the last tick's age and verdict as context ONLY |

The deadman never reads the previous verdict — a red tick one hour ago is the runner's business, not its. That is the whole point of separating them: "the alarm fired and failed" and "the alarm is not there any more" need different pages.

## Two hardening facts, both found on the first live tick (02-12-2026)

Neither was reviewable, both were measurable:

- **stdout is block-buffered under launchd.** The first armed tick sat in `state = running` with a 0-byte log for its whole run — a false "nothing happened" on the one surface the next repair session is told to start from. Cured with `PYTHONUNBUFFERED=1` in the plists plus `line_buffering=True` in the entry point ([PR #2543](https://github.com/gasyoun/SanskritLexicography/pull/2543)).
- **a long-lived worktree must declare itself LIVE to the estate's own collector.** Both of the first two unattended ticks died mid-`git grep` with `cannot change to …/cologne-census-pin` — the hourly [`uprava-light-salvage-hourly`](https://github.com/gasyoun/Uprava/blob/main/tools/worktree_salvage.py) lane had reclaimed the trees (`[REMOVED] cologne-census-pin … content on origin at salvage/cologne-census-pin@55e8addbd9 (verified)`), because *a clean tree whose content is on origin is exactly what it is built to reclaim*, and it enumerates worktrees **per repository**, so moving the tree to a private `mkdtemp()` root changed nothing. The lane now satisfies the collector's published liveness gate (H8510 `claim_pid_liveness`) instead of dodging it: each tree is named `<repo>-h8772-<pid>` (a live creator pid — true for a tick of any length) and carries a `.claim` marker (fresh inside 60 minutes). Both trees live under **`~/cologne-census-wt/`**, which is a `PINNED_RUNTIME_ROOTS` entry in [Uprava `tools/worktree_gc.py`](https://github.com/gasyoun/Uprava/blob/main/tools/worktree_gc.py) — the contract's step 0 ("a tree under a self-healing fleet runtime root is never a candidate", the `uprava-verify-wt` precedent). The name+`.claim` signals are kept as belt and braces for the claim-mode sweepers. All of it is pinned by test, so none of it can be dropped silently. A tree that still vanishes is classified **ENVIRONMENT (exit 2, "could not prove")**, never FAIL (exit 1, "the numbers moved").

The pin is additionally added with `--no-checkout` — `git log` and `git grep <sha>` read the object store, so the 1 GB working-tree checkout was never needed: the pin is one `.git` file plus that marker.

## Known pin correction (measured 02-12-2026, first complete tick)

The handoff documents the shipped report as derived at csl-orig `55e8add`. **It is not.** The first complete canary run at that pin produced 4,502,055 rows against the shipped 4,502,111 — exactly 57 short — and `--limit 15` on the clone attributes exactly 57 rows to the 15 `v02` commits between `55e8add` and the clone HEAD `cf53a42`. Shipped = pin + 57, so the artifact was derived at **`cf53a42` (2026-11-15)**, and `PIN_SHA` now names that revision. `--no-checkout` was ruled out as a cause in the same pass (identical `--limit 50` output from a `--no-checkout` and a fully checked-out worktree of the same commit).

This is the canary doing its job on its first real tick: the number every other document quotes had a documentation pin that does not reproduce it. Anyone re-deriving the report must re-measure the pin the same way rather than copy it from prose.

## What gates a tick, and what merely gets recorded

The canary's verdict is **byte-identity at the measured pin + the row count + the artifact's gzip sha256** — that trio answers the only question the lane exists for: *does the shipped number still reproduce?*

The four invariants ride along, recorded verbatim in every receipt, but they do not gate the tick on their own. Reason, measured on the first green tick: invariant 3 (**per-year commits**) compared the rows against v1 constants baked into `tools/cologne_entry_census.py`, and those constants do not describe the shipped artifact at all — all eight years differ (`34/262/352/147/159/203/253/635` vs the baked `32/248/326/141/151/200/245/580`) while the row count, the `(dict,L)` pair count and the 2019-addition count match exactly. Gating on it would page every week forever about a baseline-side artifact.

Re-baselined 14-12-2026 (Z5S completion): invariant 3 now compares against `PER_YEAR_COMMITS_V2` baked from the shipped artifact itself (verified by a direct distinct-commit count over `reports/cologne_entry_census.tsv.gz`: 4,502,111 rows, per-year `34/262/352/147/159/203/253/635`), and `TOTAL_V2` (= 4,502,111) is kept in step with `EXPECT_ROWS`. The v1 constants remain in the tool as the historical baseline named in the invariant 1–2 deltas. The `PASS_DRIFT` machinery below is unchanged: a stable named gap is a receipt field, a moved value pages.

So: `PASS` = byte-identical, no drift. `PASS_DRIFT` = byte-identical **and** at least one named invariant differs from its baked baseline (exit 0, drift in the receipt under `invariants_drift`). A drift that **moves** (a changed value, not a stable one) pages once through the estate channel — a stable, named baseline gap is a receipt field; a value that moved is news. Nothing is silent in either case.

## How the tick stays about drift, not corpus growth

`~/Documents/GitHub/csl-orig` moves forward with every correction batch (`cf53a42` at build time, 15 `v02` commits ahead of the pin). If the lane ran `--check` against the clone's HEAD it would go red on legitimate corpus growth, i.e. it would be a bad lane within a week. So the tick checks out **the pinned revision** in a detached worktree — `PIN_SHA` in [tools/cologne_census_check_lane.py](https://github.com/gasyoun/SanskritLexicography/blob/master/tools/cologne_census_check_lane.py) — and records the clone's live HEAD beside it as `corpus_ahead` / `corpus_ahead_v02_commits`, so a corpus advance is visible without being mistaken for drift.

Re-pinning is a deliberate act: `PIN_SHA`, `EXPECT_ROWS` and `EXPECT_GZIP_SHA256` move together with a re-derived `reports/cologne_entry_census.tsv.gz` **in the same PR**, and [`tests/test_cologne_census_check_lane.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/tests/test_cologne_census_check_lane.py) goes red if only one of them moves.

## Files

- [`../../tools/cologne_census_check_lane.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/tools/cologne_census_check_lane.py) — the CLI entry point (both subcommands, absolute interpreter in the plists), backed by the [`tools/cologne_census_check/`](https://github.com/gasyoun/SanskritLexicography/tree/master/tools/cologne_census_check) package: `pins` · `config` (CCC_* seams) · `util` · `paging` · `parsing` · `lake` · `runner` (the tick) · `deadman` (silence). Stdlib only.
- [`../../tests/test_cologne_census_check_lane.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/tests/test_cologne_census_check_lane.py) — 21 offline pins: `--check` stdout parsing, the deadman's silence-not-failure contract, quiet hours, re-page floor, fail-loud paging, keep-N rotation, pin-constant coupling.
- [`com.gasyoun.cologne-census-check.plist`](https://github.com/gasyoun/SanskritLexicography/blob/master/tools/deploy/cologne-census-check/com.gasyoun.cologne-census-check.plist) — the tick (Sunday 06:17 local).
- [`com.gasyoun.cologne-census-check-deadman.plist`](https://github.com/gasyoun/SanskritLexicography/blob/master/tools/deploy/cologne-census-check/com.gasyoun.cologne-census-check-deadman.plist) — the deadman (hourly at :23, `RunAtLoad`).
- Registry row: Uprava `tools/launchd_task_manifest.json` → `com.gasyoun.cologne-census-check` + `com.gasyoun.cologne-census-check-deadman`.

## Where it writes

| Surface | Path | Rotation |
|---|---|---|
| receipts | `~/DataLake/SanskritLexicography/census_check/<UTC-stamp>.json` + `.receipt.txt` | keep 26 (half a year of weekly ticks) |
| latest pointer | `~/DataLake/SanskritLexicography/census_check/latest.json` + `latest.receipt.txt` | overwritten each tick |
| tick log | `~/Library/Logs/cologne-census-check.log` | launchd owns it |
| deadman log | `~/Library/Logs/cologne-census-check-deadman.log` | launchd owns it |
| paging receipts | `~/.local/state/uprava/uprava_alert.jsonl` | the estate channel's own ledger |

The receipt JSON is the machine record: `verdict`, `check_exit`, `row_count`, the four invariants, the 10-row sample **plus its sha256 digest**, `pin_sha` / `corpus_head`, the report's gzip sha256, and the alert outcome. A reader re-derives the verdict from the receipt — never from terminal scrollback.

## Channel

Paging goes through Uprava [`tools/uprava_alert.sh`](https://github.com/gasyoun/Uprava/blob/main/tools/uprava_alert.sh) — «Вестник», bot `@samskrte_bot` → «Отдел заботы» (MG ruling 23-11-2026). The lane invents no bot and no chat; it keeps the estate's quiet-hours contract (awake 06–19 UTC, deferral logged, 6 h re-page floor per purpose) and fails LOUD when delivery itself fails (`PAGE-FAILED` on stderr, exit 4 from the deadman).

## Arm / disarm / controls

```bash
# arm (Mac)
cp tools/deploy/cologne-census-check/com.gasyoun.cologne-census-check.plist \
   tools/deploy/cologne-census-check/com.gasyoun.cologne-census-check-deadman.plist \
   ~/Library/LaunchAgents/
launchctl bootout gui/$(id -u)/com.gasyoun.cologne-census-check 2>/dev/null
launchctl bootout gui/$(id -u)/com.gasyoun.cologne-census-check-deadman 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.gasyoun.cologne-census-check.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.gasyoun.cologne-census-check-deadman.plist
launchctl print gui/$(id -u)/com.gasyoun.cologne-census-check | head -20

# disarm
launchctl bootout gui/$(id -u)/com.gasyoun.cologne-census-check
launchctl bootout gui/$(id -u)/com.gasyoun.cologne-census-check-deadman

# negative control (offline, no page): a fresh receipt must NOT trip the deadman
python3 tools/cologne_census_check_lane.py deadman

# positive control 1 — forced failure, REAL page:
#   CCC_CLONE points at a directory that is not a clone; the tick must exit 2 and page.
CCC_CLONE=/nonexistent python3 tools/cologne_census_check_lane.py run

# positive control 2 — skipped window, REAL page (bench lake, real state untouched):
CCC_LAKE=/tmp/ccc_bench python3 - <<'PY'
import json, datetime as dt, pathlib
p = pathlib.Path("/tmp/ccc_bench"); p.mkdir(parents=True, exist_ok=True)
old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=9)).strftime("%Y-%m-%dT%H:%M:%SZ")
(p / "20261123T061700Z.json").write_text(json.dumps({"run_started_at": old, "verdict": "PASS"}))
PY
CCC_LAKE=/tmp/ccc_bench python3 tools/cologne_census_check_lane.py deadman
```

`CCC_NO_PAGE=1` suppresses all delivery (dry control); `CCC_DRY_RUN=1` prints the page text without sending; `CCC_UTC_HOUR` is the quiet-hours clock seam (the H7895 lesson — a real-clock read makes a bench green in the afternoon and red all evening).

## Receipts (live-fire, 02-12-2026)

Filled by the executing session — see the H8772 handoff Evidence section and the lake receipts below:

- first unattended tick: `~/DataLake/SanskritLexicography/census_check/latest.json`
- forced failure: a `.json` receipt with `verdict=ERROR`, `exit_code=2`, and `alert.delivered=true`
- skipped window: `⚫ H8772` line in `~/.local/state/uprava/uprava_alert.jsonl`
