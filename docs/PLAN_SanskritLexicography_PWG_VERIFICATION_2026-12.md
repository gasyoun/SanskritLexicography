# PLAN — SanskritLexicography pwg_ru verification (2026-12)

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Staged by `/ask-batch` (December 2026 window, slice 1) — see the staging manifest
[ASK_BATCH_STAGING_2026-12.md](https://github.com/gasyoun/Uprava/blob/main/ASK_BATCH_STAGING_2026-12.md)
in Uprava. **Nothing in this plan executes until a queued handoff is launched.**
Prior art consumed, not rebuilt: the control-plane strangler plan
[PLAN_RussianTranslation_PWG_CONTROL_PLANE_STRANGLER_2026H2.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/PLAN_RussianTranslation_PWG_CONTROL_PLANE_STRANGLER_2026H2.md)
(Wave 1 landed 31-08-2026 as PARTIAL), the four-tier enumeration reader (FEATURES_INDEX L17),
and the Cologne census v2 lane that shipped in December (H7228/H8772/Z5S).

## Layer documents

- [ROADMAP_SanskritLexicography_2026-12.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/ROADMAP_SanskritLexicography_2026-12.md) — waves and gates
- [ARCHITECTURE_SanskritLexicography_PWG_VERIFICATION.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/ARCHITECTURE_SanskritLexicography_PWG_VERIFICATION.md) — strangler fence, store-write ban, census separation
- [IMPLEMENTATION_SanskritLexicography_PWG_VERIFICATION.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/IMPLEMENTATION_SanskritLexicography_PWG_VERIFICATION.md) — V12/V13 steps and gate triage
- [VERIFICATION_SanskritLexicography_PWG_VERIFICATION.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/VERIFICATION_SanskritLexicography_PWG_VERIFICATION.md) — selftests, canary budget, acceptance

## Decisions taken

| # | Decision | Source |
|---|---|---|
| L-F1 | Anchor wave 1 on completing the strangler V12 second-reviewer sign-off + V13 two-call canary; census hardening sequences after | MG ruling, interactive round 1, 14-12-2026 |
| L-F2 | Four-tier store re-segmentation stays parked on its existing human decision row in the Uprava GTD (measured range 12–3,212 of 11,462 rows; 2,210 unresolvable). Wave 1 performs **zero store writes**, so no wave-1 step depends on that decision | `(default, not separately ruled)` — sequencing; the parked row itself is human-only and is not re-decided here |
| L-F3 | Cologne census v2 hardening/ops and samasa benchmark follow-ups (H6260) are wave 2 | `(default, not separately ruled)` |
| L-F4 | Epistemic integrity gate RED on master (open issue [#2411](https://github.com/gasyoun/SanskritLexicography/issues/2411)) is triaged as the mechanical first slice alongside V12/V13 | `(default, not separately ruled)` |
| L-F5 | The 20 pure-Cyrillic indices stay unkeyed until a human supplies an onomasticon (H3985; rule-based keying forbidden) — recorded as external input, no agent wave | `(default, not separately ruled)` |
| L-F6 | `promote_en.py` still write-by-default (H5706 residual note) is a wave-2 hardening candidate behind the same one-write-switch rule as `promote_final_cards.py` | `(default, not separately ruled)` |

## Wave 1 (queued handoffs)

| Handoff slug | Model tier | Deliverable |
|---|---|---|
| `sanskritlexicography-pwg-v12-v13-verification` | GLM (retiered from Opus tier 14-12-2026: Claude lanes budget-gated at mint, exit 11) | V12 sign-off evidence pack + V13 bounded two-call canary + verdict document; no legacy writer disabled, no store writes |
| `sanskritlexicography-epistemic-gate-triage` | DeepSeek (retiered from Sonnet tier 14-12-2026: Claude lanes budget-gated at mint, exit 11) | Reproduce/classify/fix-or-file report for issue #2411 (and #2499/#2500 if same root) |

Later waves (not minted by this batch): census v2 hardening (L-F3), `promote_en.py`
one-write-switch hardening (L-F6), and any re-segmentation only after the parked
human decision row resolves (L-F2).

## Autonomy contract

- Store fence: wave 1 writes no `pwg_ru` store rows, runs no `--apply` promotion,
  and disables no legacy writer. The single write switch
  (`promote_final_cards.py --apply`, FINDINGS §611) stays shut throughout.
- Stop policy: stop and report when the V13 canary would exceed its two-call /
  USD 4 bound, when second-reviewer evidence cannot be produced from committed
  artifacts, or when gate triage shows the RED is a data-integrity decision
  rather than a mechanical defect. A stop report names the exact artifact missing.
- Ambiguity policy: counts from different methods stay side-by-side and
  unreconciled (the H3948 discipline — ranges, not figures). Unresolvable classes
  are declared, never guessed. New spend beyond the canary bound is a stop, not a judgment call.
- Every wave lands by PR; verdict documents cite rerunnable commands over prose claims.

## Open @DECIDE

None.

_Dr. Mārcis Gasūns_
