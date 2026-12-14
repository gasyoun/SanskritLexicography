# VERIFICATION — SanskritLexicography pwg_ru verification

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Companion to
[PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md).

## W1a checks

- Offline selftests green before and after: cohort engine selftest,
  `microstructure_four_tier_selftest.py` (read-only), provenance census `--check` mode
  if invoked — all read-only against the store (no `--apply` anywhere in the log).
- V12 pack: every sampled claim traces to a committed artifact path + hash/line;
  reviewer agreement reported as measured counts, disagreements dispositioned.
- V13 ledger: exactly ≤2 paid calls, total cost ≤ USD 4, outputs hashed, zero
  promotions (store row-count and hash unchanged pre/post — evidenced).
- Verdict document states pass/fail per criterion with the rerun command for each.

## W1b checks

- Gate command from CI rerun on the PR head: exit status recorded; the fixed
  invariant named; no allowance widened without an in-code reason string.
- `git diff` shows no store-data edits unless the defect class is a generated
  input, in which case the generator command + output diff are in the PR body.
- #2499/#2500 dispositioned (same root fixed, or separate tracked issues).

## Acceptance

- W1a: verdict document merged; legacy writers untouched (diff evidence);
  canary ledger within bound; store untouched (row-count/hash evidence).
- W1b: gate green on the PR head, or a merged triage report whose residual is a
  named data-integrity decision with reproducing command — never a silenced gate.
- Stop conditions from the autonomy contract halt the wave with the missing
  artifact named; partial verdicts stay PARTIAL, never rounded up to PASS.
