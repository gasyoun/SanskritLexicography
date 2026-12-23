# SemDom<->AK fusion eval (DH2-H6) — measured 17-12-2026

_Created: 17-12-2026 · Script: [semdom_ak_fusion_eval.py](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_fusion_eval.py) · Feeds: [semdom_ak_candidates.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_candidates.tsv) (H742 bridge, 5,590 synsets) x [semdom_ak_gold.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_gold.tsv) (frozen 200-synset gold, κ 0.677) · Signals: S1 bridge rank; S2 H774 ANNEX_PAIRS counterpart prior; S3 lemma-crosswalk depth excluded (not domain-bearing, addendum B5)._

Pre-registered verdict rule (read before the numbers): PASS if any fusion P@1 > baseline P@1 (record 17.5%) at in_top6 >= baseline

| variant | P@1 | in_top3 | in_top6 (ceiling) |
|---|---|---|---|
| baseline | 17.5% (35/200) | 34.0% | 45.0% |
| annexfirst | 17.5% (35/200) | 34.0% | 45.0% |
| rrf | 17.5% (35/200) | 34.0% | 45.0% |

**Pre-registered verdict: REFUTED** (rule above; post-hoc variants below do NOT flip it).

### Structural diagnosis (why the counterpart prior cannot fire)

- Annex rows (AK-3.x): 2592; carrying ≥1 9.x candidate: 264; carrying the bare top-level `9`: 71; carrying a candidate inside the four documented counterpart subtrees: **0**.
- The bridge DOES propose Grammar-branch (9.x) domains for annex-varga synsets, but never inside the four H774-documented counterpart subtrees — so the counterpart prior is structurally inapplicable to this candidate generator, not miswired.

### Post-hoc exploratory (labelled, hypothesis-generating — not confirmatory)

Coarse annex prior (any 9.x candidate first on AK-3.x rows; fired on 264 of 5,590 synsets):

| variant | P@1 | in_top3 | in_top6 |
|---|---|---|---|
| posthoc_coarse9x_annexfirst | 17.5% (35/200) | 34.0% | 45.0% |
| posthoc_coarse9x_rrf | 17.5% (35/200) | 34.0% | 45.0% |

- Bootstrap P@1 delta vs baseline (10k resamples, seed 20261217): annexfirst 0.0pp [0.0, 0.0], rrf 0.0pp [0.0, 0.0].
- Stratified reading: the bridge is strongest where the gold was double-annotated `agreed` and collapses on `adjudicated-A/B` rows — it fails exactly where human adjudication was needed.

## Per-stratum P@1

| stratum | baseline | annexfirst | rrf |
|---|---|---|---|
| semantic|adjudicated-A|depth_high | 6.9% (n=29) | 6.9% (n=29) | 6.9% (n=29) |
| semantic|adjudicated-A|depth_low | 3.23% (n=31) | 3.23% (n=31) | 3.23% (n=31) |
| semantic|adjudicated-B|depth_high | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) |
| semantic|adjudicated-B|depth_low | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) |
| semantic|agreed|depth_high | 23.94% (n=71) | 23.94% (n=71) | 23.94% (n=71) |
| semantic|agreed|depth_low | 23.08% (n=65) | 23.08% (n=65) | 23.08% (n=65) |

## Honest ceiling

The bridge shortlists top-6 candidates; gold outside them is unrecoverable by any fusion (baseline in_top6 = 45.0% is the universe's ceiling). Fusion only re-orders the shortlist.

_Dr. Mārcis Gasūns_
