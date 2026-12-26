# ROADMAP — SanskritLexicography (2026-12 window)

_Created: 14-12-2026 · Last updated: 25-12-2026_

_Dr. Mārcis Gasūns_

Programme view for the December 2026 `/ask-batch` slice. Index:
[PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/PLAN_SanskritLexicography_PWG_VERIFICATION_2026-12.md).

| Wave | Content | Gate / trigger | State |
|---|---|---|---|
| W1a | Strangler V12 second-reviewer sign-off + V13 two-call canary + verdict (L-F1) | Record a second review for V12 and the result of the V13 canary before any migration | 🟡 [Reviewed 25-12-2026: V12 not approved, V13 not run](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/V12_V13_VERDICT_RussianTranslation_PWG_CONTROL_PLANE_25-12-2026.md); defects repaired, receipt signed on second review, canary owed (H8976 stays open) |
| W1b | Epistemic integrity gate RED triage, issue #2411 (+ #2499/#2500 if same root) (L-F4) | Triage independently of W1a; group issues only after confirming a common cause | 🟡 Triage pending |
| W2 | Census v2 hardening/ops + samasa benchmark follow-ups (L-F3); `promote_en.py` one-write-switch hardening (L-F6) | after W1 verdict | ⏸ not minted |
| W3 | Four-tier store re-segmentation, only the resolvable class first (L-F2) | the parked human decision row in the Uprava GTD resolves | ⏸ blocked on human decision |
| — | Pure-Cyrillic onomasticon for the 20 unkeyed indices (L-F5) | human-supplied input | ⏸ external input |

Background facts the roadmap assumes (see
[.ai_state.md](https://github.com/gasyoun/SanskritLexicography/blob/master/.ai_state.md)
and [FEATURES_INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FEATURES_INDEX.md)):
strangler Wave 1 landed 31-08-2026 PARTIAL (V12/V13 owed, legacy writers fenced);
census v2 residual measured 5.88% → 0.12% (H7228) with the H8772 tick lane live and
invariant 3 re-baselined 14-12-2026 (Z5S); samasa segmentation benchmark gold
standard and baselines merged on 13-12-2026 (H6260, [#2560](https://github.com/gasyoun/SanskritLexicography/pull/2560)). W2 concerns follow-up work, not another gold release.
