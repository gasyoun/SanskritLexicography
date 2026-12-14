# ARCHITECTURE — SanskritLexicography pwg_ru verification

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Companion to
[PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md).

## Control plane under verification

- Strangler Wave 1 (landed 31-08-2026, verdict PARTIAL): scratch-only control plane
  with xAI + DeepSeek bounded to two non-promotable calls / USD 4, the proven Claude
  lane shadowed and not rewritten. V12 (second-reviewer sign-off) and V13 (two-call
  canary) are the owed verification steps; **no legacy writer may be disabled until
  both pass** — the fence this plan preserves.
- Headless cohort assets consumed as-is (FEATURES_INDEX L11–L17): cohort engine +
  admission gates, TM defect scanner, provenance census (10,773 measured / 737
  asserted / 9 absent of 11,519), four-tier enumeration reader
  (`microstructure.py` is the one sanctioned reading; the three occurrence counts
  1,474 / 1,546 / 1,455 are reported side-by-side, never reconciled).

## Store-write fence

- The one write switch is `promote_final_cards.py --apply` (plain `--merge`
  refuses; FINDINGS §611). Wave 1 never opens it.
- Four-tier re-segmentation impact stays a measured range (12 precisely resolvable ·
  990 unaffected · 2,210 unresolvable of 11,462 rows) — a range, not a figure, and
  no bulk rewrite on the four-tier rule without the unresolved-class filter.
- `promote_en.py` remains write-by-default (known residual, L-F6) — wave 1 does not
  touch it; hardening it is wave 2 behind the same one-switch rule.

## Separation from the census lane

Cologne census v2 (H7228/H8772/Z5S, `#2541`–`#2566`) is a different engine with its
own tick lane and invariant pins; wave 1 verification neither re-runs its census nor
depends on its outputs. Samasa benchmark (H6260) gold/baselines are consumed as
evidence of the current front, not re-measured here.
