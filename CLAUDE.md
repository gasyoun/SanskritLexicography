# CLAUDE.md

_Last updated: 08-12-2026_

> Org-level conventions live in [`github-spine/CLAUDE.md`](https://github.com/gasyoun/github-spine/blob/main/CLAUDE.md) and load automatically. Full orientation: [`docs/agents/repo-primer.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/repo-primer.md) and [`docs/manuals/`](https://github.com/gasyoun/SanskritLexicography/tree/master/docs/manuals).

## Core pointers

- **Offline contract-pins:** [`tests/run_offline_suite.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/tests/run_offline_suite.py) (evidence: [`tests/OFFLINE_CONTRACT_PINS_08-09-2026.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/tests/OFFLINE_CONTRACT_PINS_08-09-2026.md)).
- **Releases:** PR-gated on `master` — promote on a branch without `--tag`/`--push`, merge PR, then tag the merge commit on `origin/master`. Full flow: [`docs/agents/release-tag-flow.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/release-tag-flow.md).
- **Issue tracker & triage:** [`docs/agents/issue-tracker.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/issue-tracker.md) (PRs are not a triage surface) · [`docs/agents/triage-labels.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/triage-labels.md) · [`docs/agents/domain.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/domain.md).
- **Research roadmap:** [`ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md).
- **Memory & hazards:** [`.claude/projects/SanskritLexicography/memory/`](https://github.com/gasyoun/SanskritLexicography/tree/master/.claude/projects/SanskritLexicography/memory) · [`AGENTS.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/AGENTS.md) generated block · [`Uprava/DANGER_FACTS.md`](https://github.com/gasyoun/Uprava/blob/main/DANGER_FACTS.md).

## Irreducible domain hazards

- **`HeadwordLists/` `key1` vs `key2`:** `key1` = normalized computational key (may not match any printed form; matching/dedup/joins); `key2` = closer to printed source (retains `-`, `--`, `/` accents; editorial review).
- **Inconsistent UTF-8 BOMs:** `HeadwordLists/` exports vary (`MW-unique-key1-193978.txt` has BOM `EF BB BF`, its `key2` sibling does not). Check `head -c 3 file | xxd` before transforming and preserve the existing BOM state on write.
- **Large files:** `sanhw1.xlsx`, `DCS_statistical_evaluation.htm` (~75 MB), `DCS-Moniers-roots-w-references.html` (~16 MB), and PWG/PWK error lists — use streaming/CLI tools, not `Read`.
- **NCC MSS census unit (H7085):** Census counts printed `(catalogue, reference)` pairs from `ncc.jsonl` bodies ([`census_ncc_mss.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/works_catalogue/census_ncc_mss.py)). The VisualDCS workbook `mss` cell is **comparison only** — never a census denominator.
- **Windows `CHANGELOG.md` alias:** `CHANGELOG.md`/`changelog.md` are the same NTFS file; always `git add` the exact path `git ls-files` reports. `CHANGELOG.md` and `RussianTranslation/CHANGELOG.md` share the `1.144.x` namespace (`cut_release.py` enforces this).
- **`RussianTranslation/` — `mw_ru`:** Only English wrapper prose is translated; `<s>`, `<gram>`, and `<ls>` stay untouched.
- **`RussianTranslation/` — `pwg_ru`:** Code home for the private `pwg-ru-data` repo. Read [`docs/agents/pwg-lane-invariants.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/agents/pwg-lane-invariants.md) before touching any `pwg_ru` gate, key, or builder:
  - [`microstructure.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/microstructure.py) is the only sanctioned reading of PWG's **four** enumeration tiers; never guess an ambiguous tier.
  - `~~h<N>` in a sub-card key is a 0-based record index, **never** the printed homonym number — resolve via `pwg_homonym.py`, never re-spell.
- **Cyrillic proper nouns:** Never invent Cyrillic→SLP1 transliteration rules; use [`cyrillic_proper_noun_slp1.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/data/cyrillic_proper_noun_slp1.tsv) (`rule_derived_keys: 0`, verified by `tests/test_cyrillic_slp1_invariants.py`).

_Dr. Mārcis Gasūns_
