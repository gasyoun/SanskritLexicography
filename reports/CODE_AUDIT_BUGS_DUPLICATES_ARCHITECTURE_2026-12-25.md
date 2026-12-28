# Code audit — bugs, duplicate logic, architecture

_Created: 25-12-2026 · Last updated: 25-12-2026_

Audited at commit [`07f3a2c2`](https://github.com/gasyoun/SanskritLexicography/commit/07f3a2c2). Author: Claude Opus 5.6 (`claude-opus-5-6`), Claude Code. Nothing was fixed in this pass.

"Reproduced" means the code was run and showed the defect, offline and in temporary folders. "Read" means found by reading only.

## A. Wrong meaning in the Russian PWG layer

_Items 1–3 were fixed on 28-12-2026; see [ABBREVIATIONS_RU.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ABBREVIATIONS_RU.md). The text below describes the state on 25-12-2026._

1. **`v. a.` is read as "vor allem"; PWG means "so viel als".** 6,528 of the 6,566 tagged occurrences in csl-orig `pwg.txt` are "so v. a.", as in "Saft so v. a. Kraft". [`pwg_ab_ru.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_ab_ru.py) gives «преим.» and [`pwg_tm_generate.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_generate.py) gives «особенно». The second map said «т. е.», which is close to right, until H3434 changed it and pinned the wrong value in a selftest. The [R15 gate verdict](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/wave2_receipt/R15_GATE_VERDICT.md) counts the old value as a serious error. [`build_entry_anatomy.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/EntryAnatomy/build_entry_anatomy.py) has the correct reading.
2. **`med.` is rendered «мед.» (medicine); in PWG it is almost always the middle voice.** There are 1,936 tagged occurrences. Of 40 taken at regular intervals, 39 are the middle voice and one is "eines med. Autors". The risk was noted in [`ABBREVIATIONS_RU.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ABBREVIATIONS_RU.md) but never measured. Under the ruling of 02-09-2026 grammatical labels stay Latin, so `med.` belongs with `Med.` in `BUCKET_B`.
3. **Two abbreviation maps disagree on 22 shared tokens.** `FORMULA_RU` is wrong on at least two: `u.` is «и» (PWG: mostly "unter", «под») and `Z.` is «стр.» (PWG: "Zeile", «стк.»). In [`promoted.jsonl`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/wave1_b_slice/promoted.jsonl) 35 of 59 formula rows differ from the glossary; most differences are style only.

## B. Code that runs today

4. **Windows quoting breaks the scheduler's canary and the daily judge.** Reproduced. [`nonstop_scheduler.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/nonstop_scheduler.py) and [`spot_check_daily.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pilot/spot_check_daily.py) use `shlex.quote` with `shell=True`. Both selftests fail on Windows and pass when only the quoting is replaced. The scheduler's own docstring names Windows Task Scheduler as its timer. CI runs only on Ubuntu, so it stays green.
5. **The English promoter can keep an old translation over a new one.** Reproduced. [`promote_en.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/promote_en.py) merges senses from every input file, attaches the first match and labels it with the first file's provenance. The Russian promoter reports the same input as a conflict.
6. **Grammatical tags add false genders to the union headword list.** Reproduced. [`build_union.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/build_union.py) keeps every letter m, f or n inside a `<lex>` tag, so `fem.` counts as feminine and masculine, and `nom.` as masculine and neuter. 983 of 323,665 headwords get a wrong gender; 142 lose feminine-only status, for example `vartamAnI`. The 237 automatic folds do not change; the manual-review candidates may.
7. **`--seed` does not make the Renou H4 intervals repeatable.** [`renou_h4_citation_bias.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/renou_h4_citation_bias.py) seeds from `hash()` of a string, which Python changes on every start. Two starts gave different seeds. The shares themselves are not affected.
8. **Two rules for the same nasal spelling disagree.** Reproduced. `heritage_forms_oracle.py` treats `kumBa` and `kuMBa` as equal; `heritage_phase6_crossval.py` does not, although it cites the same rule. The effect on the published cross-validation was not measured.

## C. New PWG pipeline, before cutover

`src/pwg_pipeline` is not connected to a production writer, so none of these has done harm. They come on top of the [V12 verdict](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/V12_V13_VERDICT_RussianTranslation_PWG_CONTROL_PLANE_25-12-2026.md) and should be closed before a reviewer signs.

9. **A failed call cannot be retried in the same campaign.** Reproduced. Artifacts are unique by campaign, kind and hash, so an identical request is refused at a new path. The retry leaves one unfinalized call and uses up a call slot.
10. **Two identical replies leave a paid call unaccounted.** Reproduced; same cause as 9.
11. **The dollar ceiling does not limit timeouts.** Reproduced: with a USD 0.04 ceiling, eight timed-out calls worth up to USD 0.27 were allowed, because a timeout counts as zero. The docstring accepts the undercount; in practice only the call limit protects the budget.
12. **An empty or refused reply is stored as `succeeded`.** Reproduced with `{"error": "refused"}` and no served model. The model-substitution check is skipped when the model name is missing.
13. **Promotion can lose rows written by another process.** Reproduced: a row added between `prepare` and `commit` vanished. The "before" hash is recorded but never compared. A backup exists.
14. **Promotion accepts a review receipt for another commit or bundle.** Reproduced. The V12 verdict already lists this as an observation.

## D. Duplicate logic

15. An AST comparison found 57 groups of identical functions of six or more lines, about 920 redundant lines.
16. File hashing has at least 28 definitions with 17 different bodies. `find_results` exists 5 times and the 31-line `is_true_headword_v1` twice.
17. The Wilson interval has 7 copies with incompatible return shapes. Their numbers agree.
18. SLP1-to-IAST conversion has about 12 copies, although `sanskrit_util.from_slp1` exists.

## E. Architecture

19. 504 files change `sys.path` (603 calls); there is no installable package, which is the main reason helpers are copied.
20. About 40 scripts default to another computer's folders (`C:/Users/user/…`, `/Users/mac/…`). Most accept an override; `bhs_dcs_mw_key2_crosswalk.py` appears not to.
21. No CI job runs on Windows, although Windows is a production platform here. Item 4 is the result.
22. 21 selftests are named in no workflow. 19 pass. `h2189_profile_ab` fails on this workstation because its Claude launcher is not the npm one, and `h7241_split_window` is a finished one-time script.

## Checks

- 146 test files and CI selftests run on Windows: 141 passed, 5 failed.
- Two failures are item 4. `cloud_window` compares two clock readings that can be equal on Windows. `gate_evidence_selftest` needs `rdflib`, which is not installed here. `translation_memory` hit one "access denied" and then passed 4 of 4 reruns.
- Ruff found no undefined names or syntax errors.
- Not reviewed line by line: `coordinator.py`, `headless_worker.py`, most one-off `HeadwordLists` scripts.

_Dr. Mārcis Gasūns_
