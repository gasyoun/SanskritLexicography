# Maturity audit — the dictionary-making factory

_Created: 25-12-2026 · Last updated: 25-12-2026_

**Audited tree:** `origin/master` @ `a1b4ad3ddfd2c517c165ebc2a33996b8d7b9cc2e` · **Auditor:** Claude Opus 5.6 (`claude-opus-5-6`), Claude Code · **Mode:** report-only, nothing repaired.

## Verdict: about 5/10

The machinery rates 7–8. The dictionary it has finished rates 2–4. The output is almost entirely unverified by humans.

Scores are the auditor's judgement on a 1–10 scale, informed by the estate's 10-step verification ladder (5 = repeats on pinned inputs, 7 = reproduced by another checker, 10 = effect confirmed by another executor). Each row states its evidence. The averages are plain means and carry no more precision than the rows.

## Practical — mean 5.1

| Aspect | Score | Evidence |
|---|:-:|---|
| Source data and headwords | 8 | 323,422-headword union over 15 dictionaries; MW and PWG lists stable 2014→2026. 122 suspected typos awaited scan verification as of 08-09-2026 ([PRINT_READINESS](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/PRINT_READINESS.md)) |
| Release and archiving | 8 | DOI deposits; PWG translation memory released as JSONL, TMX, TEI Lex-0 and OntoLex (v1.0.2, 24-12-2026) |
| Translation pipeline | 7 | Masked markup and fail-closed promotion ([logic review 02-10-2026](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/PWG_RU_TRANSLATION_LOGIC_REVIEW_02-10-2026.md)); 93.5 % of stored rows assert a provenance that was never measured ([synthesis 13-11-2026](https://github.com/gasyoun/SanskritLexicography/blob/master/SYNTHESIS_SANSKRITLEXICOGRAPHY_2026-11-13.md)) |
| Automated checks | 7 | Last 60 workflow runs on master all succeeded (25-12-2026). Branch protection requires only `RussianTranslation gates`, `UTF-8 validity` and `paper-priv-guard`; the offline contract pins and epistemic gate are not required |
| Finished volume | 4 | MW→Russian complete, about 287,000 cards, checked by AI judges only. PWG→Russian: 11,519 sense rows (04-09-2026), 254 headword clusters (28-07-2026) of about 106,000 headwords |
| Real users | 3 | 29 asset downloads of the current translation-memory release (25-12-2026) |
| Editorial finish | 2 | 3 PWG rows human-approved ([store audit 27-08-2026](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/reports/PWG_RU_TRANSLATION_STORE_AUDIT_27-08-2026.md)) |
| Resilience | 2 | One human account in the GitHub contributor list; the others are bots |

## Scientific — mean 4.8

| Aspect | Score | Evidence |
|---|:-:|---|
| Research honesty | 8 | 307 indexed findings plus gap, contradiction, assumption and dead-end registers; integrity check passes; failed results kept |
| Lexicographic depth | 7 | Four-tier PWG sense structure, citation apparatus and supplement layers are modelled |
| Benchmarks | 4 | [sandhi-bench](https://github.com/gasyoun/SanskritLexicography/blob/master/sandhi-bench/README.md): 7,979 items, text-disjoint splits. samasa-bench is not usable as gold: its [compound column](https://github.com/gasyoun/SanskritLexicography/blob/master/data/samasa_gold.tsv) holds truncated quiz questions and [κ is −0.0025](https://github.com/gasyoun/SanskritLexicography/blob/master/reports/H6260_samasa_bench_summary.csv). Score corrected from 5 the same day |
| Measurement validity | 4 | The 84.4 % corpus-alignment precision is [LLM-judged](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/gold/precision_report.md). 20 rows carry an identified human reviewer. Rigveda word alignment scored 10.5–29.2 % against an 85 % bar and was correctly excluded |
| Publications | 4 | Many drafts, few found marked submitted, no acceptance found by text search. Counts stay in the private paper register |
| Outside validation | 2 | No independent replication and no second human annotator found |

## Defect found: AI votes stored as `human_label`

**Fixed 25-12-2026**, after the audit: rows now name their AI judge and carry `panel_label`, and the agreement tool refuses labels without a named human reviewer. The text below records the state at audit time.

[`saru_gloss_double_review.jsonl`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/gold/saru_gloss_double_review.jsonl) holds 326 rows with a `human_label` field and no reviewer id. They are the votes of three AI models, written by [`saru_gloss_aggregate.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/saru_gloss_aggregate.py) (lines 257–267) so that the agreement tool would accept them. The [companion report](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/gold/saru_gloss_precision_report.md) discloses the AI panel, but the data file does not. Any agreement figure computed from this file is agreement between models. The audit itself repaired nothing.

## Movement since the October audit

Baseline: [MATURITY_DATA_ESTATE_2026-10-10](https://github.com/gasyoun/SanskritLexicography/blob/master/reports/MATURITY_DATA_ESTATE_2026-10-10.md) (3.4/5). It covered data-estate engineering, so its headline is not comparable with this one.

| October lever | State on 25-12-2026 |
|---|---|
| Headword export must fail closed | `headword_diff.py` now contains non-zero return paths; read in code, not executed |
| Epistemic gate in required CI | Runs on pull requests and master, and passes; still not a required check |
| Machine-check the documented pin count | CLAUDE.md quotes 269 pins, re-collected 24-12-2026; no CI assertion of that figure was found by text search |

## Top three levers

Dates, sizes and the 500-word list: [Road to 10](https://github.com/gasyoun/SanskritLexicography/blob/master/reports/ROAD_TO_10_DICTIONARY_FACTORY_2026-12-25.md).

1. **Human judgement on a sample.** Two Sanskritists label the same 200–300 PWG→Russian senses; report agreement. Lifts measurement, editorial finish and the papers together.
2. **Finish one small slice.** 500 common headwords taken to human-approved, citable and readable. Proves the whole route.
3. **Submit the papers that are ready.** Peer review is the missing outside check.

New gates, registries and audits should wait: that side is already ahead of the output.

## Limits

- PWG figures date from July to September 2026. The translation store is not in the audited clone, so nothing was recounted.
- "None found" for submissions, replication and second annotators means a text search, not a full census.
- The full offline suite was not run on the audited tree; CI evidence is used. On Windows, `tests/test_cologne_census_check_lane.py` passes there (29 passed, 1 skipped).
- No independent verifier has reviewed these scores.

## Commands

Run 25-12-2026, about 14:09–14:20 UTC:

    gh run list --branch master --limit 60 --json conclusion,workflowName,createdAt
    gh api repos/gasyoun/SanskritLexicography/contributors
    gh api repos/gasyoun/SanskritLexicography/releases?per_page=30
    gh api repos/gasyoun/SanskritLexicography/branches/master/protection/required_status_checks
    python tools/epistemic_integrity_check.py --dir .

_Dr. Mārcis Gasūns_
