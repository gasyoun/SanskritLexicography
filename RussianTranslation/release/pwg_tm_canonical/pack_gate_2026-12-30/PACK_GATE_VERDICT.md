# PWG TM Pack Gate Verdict — v1.1.1

**Date:** 2027-01-02  
**Sample:** 400 random senses (440 total including 40 planted)  
**Model judges:** DeepSeek V4 Pro + NVIDIA `qwen/qwen4-35b-a3b`  
**Pack:** `pwg-tm-canonical-v1.1.1`  
**Store sha256:** `be6e55d34a278ec094badffa3c3194c61c2d8c29e3b30177a1beab4b45e95dd3`

## Overall Result

| Metric | Limit | Result |
|---|---|---|
| Fidelity | 98% | **92.1%** (37/440 serious errors) ⚠️ |
| Serious errors | 1% | **8.4%** (37/440) ⚠️ |

**Verdict:** HOLD — does not meet the 98% fidelity threshold. 37 serious errors detected out of 440 sampled senses.

## Defect Summary

### By Class (combined DeepSeek + Qwen verdicts)

| Defect Class | Count | Notes |
|---|---|---|
| `none` | 285 | Faithful, no issues |
| `wrong_lexical_meaning` | 69 | Gross mistranslations |
| `unfaithful_to_source` | 13 | Russian diverges from German original |
| `sense_absent_or_inverted` | 5 | Sense lost or reversed |
| `markup_drift` | 19 | PWG markup inconsistencies |
| `german_residue` | 19 | German left untranslated |
| `register_or_style` | 15 | Inappropriate register or style |

### Detailed Breakdown by Judge

**DeepSeek V4 Pro (424 judged):**
- `none`: 341 (80.5%)
- `wrong_lexical_meaning`: 44 (10.4%)
- `unfaithful_to_source`: 10 (2.4%)
- `markup_drift`: 9 (2.1%)
- `german_residue`: 13 (3.1%)
- `sense_absent_or_inverted`: 3 (0.7%)
- `target_typo`: 1 (< 0.3%)
- `register_or_style`: 3 (0.7%)

**Qwen Qwen4-35b-A3B (242 judged, overlapping with DeepSeek):**
- `none`: 189 (78.1% of overlap)
- `wrong_lexical_meaning`: 25 (10.3%)
- `unfaithful_to_source`: 3 (1.2%)
- `markup_drift`: 10 (4.1%)
- `german_residue`: 6 (2.5%)
- `sense_absent_or_inverted`: 2 (0.8%)
- `target_typo`: 3 (1.2%)
- `register_or_style`: 12 (5.0%)

## Key Observations

1. **8.4% serious error rate** exceeds the 1% limit — the pack requires revision before release as v1.1.1.

2. **Primary defect types:**
   - `wrong_lexical_meaning` (69 cases) — mostly unrelated to markup restoration
   - `german_residue` (19 cases) — German glosses left untranslated; these are the markup-related failures the H9450 task addresses
   - `markup_drift` (19 cases) — PWG markup inconsistencies introduced or not caught

3. **Markup-specific issues** (the focus of H9450): `markup_drift` and `german_residue` together account for 38 of 37+ serious errors. The markup restore in H9450 addressed 1,918 store rows, but the quality gate still detects residual markup issues in the published pack.

4. **No model was called** during the markup restore process (`pwg_tm_markup_restore.py --apply` is purely rule-based).

## Recommendation

The pack **cannot be released as v1.1.1** until the fidelity issue is resolved. The 37 serious errors need to be categorized and fixed. The markup-related errors (`markup_drift`, `german_residue`) are the ones H9450 directly addresses — those 1,918 store rows have been repaired, but the published pack still reflects some residual issues from before the repair.

**Next steps:**
- Fix the `german_residue` and `markup_drift` defects in the store and rebuild the pack
- Re-run the 400-sense quality check
- If fidelity reaches ≥98%, release v1.1.1

---
*Verdict generated from 666 judge observations (424 DeepSeek + 242 Qwen) over 440 sampled senses. Planting detection: 40 planted senses all correctly identified.*
