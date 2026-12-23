# RESEARCH AGENDA SL gen-2 · Part 01 — New testable hypotheses

_Created: 16-12-2026 · Index: [README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md)_

Eight hypotheses, IDs `DH2-H1..H8` ("generation 2"). Every entry: claim · committed data (+ join key where reuse) · method with ACL precedent where one exists · expected figure · research read · learner read · nearest existing ID + delta · data-readiness. Hypotheses resting on human-labeled samples specify a frozen gold + Cohen's κ + P/R/F1. None is a reword: each cites the nearest existing row and states what it adds.

### DH2-H1 — Witness collapse predicts correction concentration

**Claim.** Headwords whose witness families collapse under the E47 ladder (corroborated share 55.9 % → 34.7 % naive→families; P3 28.5–33.8 % single-family) carry measurably higher correction-event rates than corroborated headwords — correction effort is not uniform, it tracks derivational isolation.

**Data.** [data/witness_tiers.json](https://github.com/gasyoun/SanskritLexicography/blob/master/data/witness_tiers.json) (per-headword family partition over the 15-dict union) × `correction_events_release.csv` (52,498 events × 43 dicts × 210 correctors, 2014–2026, published by [csl-observatory](https://github.com/sanskrit-lexicon/csl-observatory), asset [E32](https://github.com/gasyoun/SanskritLexicography/blob/master/FEATURES_INDEX.md)). Join key: **dict-siglum × headword**, normalized through the sanctioned `form_key` (the [§487 lesson](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md): a cross-scheme join is a transliteration step).

**Method.** Rate ratio per family-count bucket + χ²; logistic model on the event indicator; frozen hand-checked gold **n=200, Cohen's κ ≥ 0.7 gate** (the [§493](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) routing-κ discipline), then per-bucket P/R/F1 for the "will-be-corrected" prediction. Gold discipline per [SemEval-2020 Task 1](https://aclanthology.org/2020.semeval-1.1/) (annotated, high-quality gold before any system claim).

**Expected figure.** Correction-rate-by-family-count bar chart with CIs + a 15-dict × family heatmap (Viz V1/V2).

**Research read.** Annotation-error epidemiology for collaborative historical lexicography — the "where do errors live" question with a derivation-graph answer; publishable at WSC-CSDH / LaTeCH-CLfL-class venues. **Learner read.** A per-headword trust badge: "this word stands in 12 dictionaries" vs "this word rests on one family".

**Nearest existing ID + delta.** E47 (the independence map) and the correction census (E32; A31's origin typology) exist side by side and have **never been joined** — delta is the join and its predictive claim. Readiness: **high** (both feeds committed/published).

### DH2-H2 — Anthology-mediated citations resolve worse than direct-witness citations

**Claim.** `<ls>` citation windows bounded by 19th-century anthologies/compilations (the two dating-invalid sigla of the [E53 dating table](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/work_dating_table.json) — `Spr.` and `ŚKDR.`, which between them bound [11,771 of 43,990 windows](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md), FINDINGS §623) misresolve (wrong or unverifiable verse address) at a higher rate than windows citing the primary witness directly.

**Data.** The E38 `<ls>` citation graph ([csl-atlas/data/citations](https://github.com/sanskrit-lexicon/csl-atlas/tree/main/data/citations); 828,505 resolved citations, 912 texts, 11 dicts) + the E53 table (45 works, 33 sources, witness/authority classes). Join key: **citation window → text node → witness class**.

**Method.** Stratified sample (n=150 per class) hand-verified against concordances using the [mw_ls_textattest.py](https://github.com/gasyoun/SanskritLexicography/blob/master/data/mw_ls_textattest.py) harness pattern; two-proportion comparison with a shuffled-null control (the house style of the A33 chance-baseline discipline, `analyze_sense_order_null.py`); κ on the double-adjudicated subset.

**Expected figure.** Misresolution rate by witness class with the null band; a per-dict top-offender list.

**Research read.** Quality consequences of a typed citation apparatus — evidence that witness-vs-authority typing (§623/§624) is not bookkeeping but a measurable predictor of resolution failure. **Learner read.** A "quotation verified / anthology-mediated" badge on rendered citations.

**Nearest existing ID + delta.** FINDINGS §623/§624 are censuses (counts and identity rulings); DH2-H2 adds the **quality consequence** — delta: from census to causal test. Readiness: **medium** (sampling effort; harness exists).

### DH2-H3 — Stable categories, drifting collocates

**Claim.** Category-level stability coexists with lexical-level drift: varga composition was ruled statistically unchanged ([CONTRADICTIONS §2](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md)), yet per-period collocate sets differ measurably from the all-corpus set — "stable frame, shifting fillers".

**Data.** kosha manifest feeds `dcs-sintagmatic-appendix6-periods` (19,076 rows, 7 period files) vs `dcs-sintagmatic-appendix7` (82,800 rows all-corpus), registered in [kosha/data/manifest/datasets.json](https://github.com/gasyoun/kosha/blob/main/data/manifest/datasets.json) (graduated from GAPS §8 → [FINDINGS §489](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md)). Join key: SLP1 lemma (`form_key`) × collocate rank.

**Method.** Per-lemma collocate overlap and rank correlation (period vs all-corpus), permutation null; graded-change scoring protocol after [SemEval-2020 Task 1](https://aclanthology.org/2020.semeval-1.1/); the diachronic framing after [Hamilton et al. 2016](https://aclanthology.org/P16-1141/).

**Expected figure.** Drift-vs-stability decomposition table; a period-overlay collocate-network thumbnail per case lemma.

**Research read.** Diachronic collocation stability in Sanskrit at the lexical layer — the empirical twin of the varga ruling. **Learner read.** "This word's neighbours changed between Vedic and classical usage."

**Nearest existing ID + delta.** FINDINGS §488/§489 measured the networks' existence and nesting; CONTRADICTIONS §2 ruled the category layer — delta: the **layer decomposition** (category-stable vs lexical-drift). **Boundary:** the collocation tables are VisualDCS-owned; the statistics pass routes there ([GAPS §8 residual owner](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md)), consumption of the result here. Readiness: **high** (feeds committed; UTF-16LE Cyrillic twin dedup first, per §489).

### DH2-H4 — BHS hybrid forms are rank-recoverable, human-adjudicated

**Claim.** A small Edgerton-correspondence-seeded form matcher (≤30 phonological BHS↔SK rules, candidate **ranking** only) places ≥25 % of the 13,604 MW-missed BHS headwords into MW's top-10 candidates with P@10 ≥ 0.6 on a frozen adjudicated gold.

**Data.** [HeadwordLists/bhs_dcs_mw_key2_crosswalk.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/bhs_dcs_mw_key2_crosswalk.tsv) (18,188 rows; H4744, byte-identical re-runnable) + the 15-dict union (C13). Gold: a review-sheet adjudication of **n=300 misses, κ ≥ 0.7**, then P@10/MRR against it (BLI evaluation protocol; VecMap precedent [Artetxe et al., P18-1073](https://aclanthology.org/P18-1073/), live-verified in the [TM memo](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ACL_TM_CROSSWALK_MEMO.md) §4a).

**Fence respected explicitly.** The H1472 character-rule fence ("closed only by a third lexicon — never by a character rule") governs *keying* nominal pools; here correspondences seed a **ranker whose output is never auto-merged** — the ACC×NCC C/D-tier pattern ([ROADMAP_ACC_NCC.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ACC_NCC.md)): every recovery is human-approved or rejected on a sheet.

**Expected figure.** P@k curve vs a form_key-only baseline; per-rule hit table (which BHS correspondences carry the recoveries).

**Research read.** Historical-hybrid lexical recovery with a quantified dictionary-gap payoff (the Buddhist-dictionary gap is 74.8 % of BHS headwords, C20). **Learner read.** Buddhist Hybrid forms linked to their classical equivalents in the reading UIs.

**Nearest existing ID + delta.** C20 census (measured the gap) + the ACC×NCC tiered matcher (built the adjudication machinery) — delta: **rule-seeded recovery of the misses**, not matching or measuring. Readiness: **high** (inputs committed; adjudication is the human cost).

### DH2-H5 — Definition-generation quality is typology-conditioned

**Claim.** RU definition-generation scores vary systematically by lexicographic definition type: synonym-gloss-type definitions score lower than analytic/explicitatory ones — some entry kinds translate well, others structurally do not.

**Data.** [data/defgen_ru_third_reference/ru_ref_per_item.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/defgen_ru_third_reference/ru_ref_per_item.tsv) + [ru_ref_scores.json](https://github.com/gasyoun/SanskritLexicography/blob/master/data/defgen_ru_third_reference/ru_ref_scores.json) (the 287-headword three-witness census, F48 lane) × [data/definition_typology_gold.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/definition_typology_gold.tsv) + the 300×7 stratified pool ([DEFINITION_TYPOLOGY_POOL_300x7_2026.md](https://github.com/gasyoun/SanskritLexicography/blob/master/data/DEFINITION_TYPOLOGY_POOL_300x7_2026.md)). Join key: **headword × dict-siglum**.

**Method.** Per-class mean score + bootstrap CI; ordered logit on the graded scores; the typology gold is already a committed labeled sample (κ infrastructure present) — the join needs no new annotation on the intersection sample.

**Expected figure.** Score-by-typology-class box plot with CIs; a "which entry types render well" summary row.

**Research read.** Definition-generation evaluation conditioned on lexicographic type — the eval side of the [Generationary](https://aclanthology.org/2020.emnlp-main.585/) dictionary-generation lineage (Bevilacqua, Maru & Navigli, EMNLP 2020), with sense-level resource alignment precedent [Patel & Kulkarni, 2024.iscls-1.1](https://aclanthology.org/2024.iscls-1.1/) (Word Sense Alignment of Sanskrit Lexica, 7th ISCLS). **Learner read.** Learners see which card types the machine renders reliably.

**Nearest existing ID + delta.** F48/H2408 built the defgen eval; the WS2-4 typology pass built the labels — delta: **the typology × score join** (both committed, never crossed). Readiness: **high**.

### DH2-H6 — Rank fusion beats the single semdom bridge

**Claim.** Reciprocal-rank fusion of the machine candidate list (top-6 per synset) with the grammatical-annex symmetry signal lifts top-1 precision on the adjudicated gold above the current bridge's 17.5 % at fixed coverage.

**Data.** [data/semdom_ak_candidates.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_candidates.tsv) (5,590 synsets × top-6), [data/semdom_ak_gold.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_gold.tsv) (200-synset adjudicated gold, κ 0.677), the annex table builder [semdom_ak_annex_table.py](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_annex_table.py) (H774 symmetry) — the full [C19](https://github.com/gasyoun/SanskritLexicography/blob/master/data/SEMDOM_AK_CROSSWALK_2026.md) stack, committed.

**Method.** RRF + per-signal ablation on the frozen gold; P@1 and coverage curve; re-κ check on any re-adjudication. Gold discipline follows the WSD unified-evaluation framing of [Raganato et al., E17-1010](https://aclanthology.org/E17-1010/) (EACL 2017).

**Expected figure.** P@1-vs-coverage curves, one per signal + fusion; the ablation table.

**Research read.** Multi-signal alignment of semantic-domain inventories — the SIL semdom ↔ Amarakośa map moves from shortlist to measured precision (the H742 "a shortlist, not labels" caveat becomes a quantified claim). **Learner read.** Semantic-domain navigation over the classical thesaurus in the learner UIs.

**Nearest existing ID + delta.** C19/H742 (the crosswalk + κ gold) and H774 (the annex symmetry) — delta: **ensemble + precision/coverage measurement**. Readiness: **high**.

> **MEASURED 17-12-2026 → REFUTED as specified; graduated to [FINDINGS §658](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) on 23-12-2026.** Pre-registered verdict on the frozen gold: baseline/annex-first/RRF all P@1 17.5 % (35/200 — the record figure reproduced exactly), in-top-6 ceiling 45.0 %. Structural diagnosis: **0 of 2,592 annex-varga rows** shortlist a candidate in the four documented counterpart subtrees (264 carry 9.x candidates in other Grammar branches) — the WordNet-noun-gloss bridge is structurally blind to the H774 counterpart branches; the labelled post-hoc coarse-9x prior also lands at 17.5 %. Stratified: `agreed` 23.0–23.9 % vs `adjudicated-A` 3.2–6.9 % / `adjudicated-B` 0 %. Do not re-run this fusion as specified; the named next step is a Grammar-branch-aware candidate generator (function-word/POS evidence). Script: [`data/semdom_ak_fusion_eval.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_fusion_eval.py); report: [`data/SEMDOM_AK_FUSION_EVAL_17-12-2026.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/SEMDOM_AK_FUSION_EVAL_17-12-2026.md).

### DH2-H7 — Markup under-marking predicts translation defect classes

**Claim.** Per-dict markup under-marking rates (E39: e.g. `sch <ab>` at 0.07 per 1,000 entries, the "abbreviation-tagging start that never happened") predict `AB-MUTATED`-class defect rates in the machine-translation gates (FINDINGS §601: 81 AB-mutated rows in the H2684 n=400 sample) — source encoding quality is a leading indicator of MT defect classes.

**Data.** [data/markup_tag_census.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/markup_tag_census.tsv) (671 rows, 96 tags, 17.5 M hits) × per-dict gate-flag tallies aggregated from `pwg.tm.gate.v1` outputs over the promoted tier (the §601 census predicates). Join key: **dict-siglum**.

**Method.** Dict-level correlation (n = 15–43, honest small-n CI), Fisher exact on the sample crossing; per-dict defect-rate table as the deliverable. Pre-registered verdict rule before reading (the telemetry-first discipline).

**Expected figure.** Under-marking × defect-rate scatter with the per-dict labels; Viz V5.

**Research read.** Resource-encoding quality → downstream MT robustness: a quantitative bridge between digitisation quality and NLP outcomes. **Learner read.** Which source dictionaries render most reliably in the student UIs.

**Nearest existing ID + delta.** E39 (the census) and §601 (the gate findings) — delta: **the predictive join**. Readiness: **medium** (needs per-dict defect tallies aggregated from gate logs — bounded ETL).

### DH2-H8 — The retraction/supersession graph is a measurable epistemic instrument

**Claim.** The supersession graph over FINDINGS rows ([data/findings_supersession.json](https://github.com/gasyoun/SanskritLexicography/blob/master/data/findings_supersession.json), committed but unsurfaced) clusters by defect class (denominator artifacts, keying, dating, stale pointers), and figures citing superseded rows — the [13 stale cites / 187 broken anchors](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS_SS_CITATION_SWEEP_REPORT_01-11-2026.md) class — concentrate in 1–2 of those classes rather than uniformly.

**Data.** `findings_supersession.json` + the citation-sweep report + the [episteme dashboard](https://gasyoun.github.io/SanskritLexicography/episteme/) state.

**Method.** Graph census (chain lengths, class distribution vs uniform with a χ²/permuted null); a "days-to-supersession per defect class" decay table.

**Expected figure.** The supersession graph rendered (Viz V3) + the class-concentration table.

**Research read.** Epistemic-infrastructure science: how a long-running research program audits its own numbers — genuinely novel DH-venue material (the repo's contradiction-graph method, formalized and measured). **Learner read.** "Why did this number change?" — the dashboard shows the chain, not just the new value.

**Nearest existing ID + delta.** The week-2 synthesis themes 1–2 and the H7595 citation sweep — delta: from ledger narrative to **quantitative graph model**. Readiness: **high** (all inputs committed).

---

_[Part 01 of 6 · Index](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md) · [Part 02 — Visualisations](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/02-visualisations.md)_

_Dr. Mārcis Gasūns_
