# IMPLEMENTATION — SanskritLexicography pwg_ru verification (wave 1)

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Companion to
[PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md).

## W1a — V12/V13 verification (GLM, hard — retiered from Opus tier at mint 14-12-2026)

1. Re-read the strangler plan's V12/V13 sections and its Wave-1 verdict record;
   enumerate exactly which artifacts V12 sign-off requires.
2. Produce the V12 second-reviewer evidence pack from committed artifacts only
   (no new model spend): reviewer identity/method, sampled rows, agreement
   measurement, disagreements with dispositions. If committed artifacts cannot
   support sign-off, stop and report the missing artifact (autonomy contract).
3. Run the V13 two-call canary within its bound (two non-promotable calls, USD 4
   cap, xAI + DeepSeek lanes as specified; proven Claude lane shadowed). Ledger
   every call's cost/output hash; the canary promotes nothing.
4. Write the verdict document (pass/fail per V12/V13 criterion, with rerunnable
   commands): legacy-writer disable stays fenced unless the verdict says pass —
   and even then the disable itself is a follow-up human-approved step, not this handoff.
5. Zero store writes throughout: no `--apply`, no store row edits, no writer changes.

## W1b — epistemic gate triage (DeepSeek, medium — retiered from Sonnet tier at mint 14-12-2026)

1. Reproduce issue [#2411](https://github.com/gasyoun/SanskritLexicography/issues/2411)
   with the exact gate command from CI on current `master`; capture the first
   failing invariant, not the whole cascade.
2. Classify: stale pin vs gate defect vs data defect, with file/line evidence.
   Check whether [#2499](https://github.com/gasyoun/SanskritLexicography/issues/2499)
   (findings-data hub regen) and [#2500](https://github.com/gasyoun/SanskritLexicography/issues/2500)
   (primer CI inventory) share the root or are independent.
3. Fix only the mechanical class (pins, registries, generated inputs) in-PR;
   file precise follow-up issues for anything needing a data-integrity ruling.
4. Re-run the gate to green or to a named, evidence-backed residual — never
   silence it by widening allowances without a recorded reason.

## Out of scope

Store re-segmentation and any `--apply` promotion, census v2 re-runs, legacy-writer
disablement, onomasticon keying (L-F5), `promote_en.py` hardening (wave 2).
