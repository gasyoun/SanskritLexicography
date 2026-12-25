# Road to 10 — the dictionary-making factory

_Created: 25-12-2026 · Last updated: 25-12-2026_

Follows the [maturity audit](https://github.com/gasyoun/SanskritLexicography/blob/master/reports/MATURITY_DICTIONARY_FACTORY_2026-12-25.md) (about 5/10). Author: Claude Opus 5.6 (`claude-opus-5-6`), Claude Code.

## Answer

The three levers take the factory from about 5 to about 7. They do not reach 10. The last three points need other people: a second person who can run it, readers who depend on it, and an outside team that repeats a result.

## The three levers, as dated by MG on 25-12-2026

| Lever | When | Done when |
|---|---|---|
| 1. Two Sanskritists label the same 200–300 PWG→Russian senses | one month in 2027 | both label files exist and the agreement figure is published |
| 2. 500 common headwords, human-approved and published | after lever 1 | all 500 approved, citable and readable online |
| 3. Submit the ready papers | about 5 years for the whole portfolio | each paper has a journal decision |

Lever 1 goes first because it measures two things lever 2 needs: how often the Russian is wrong, and how many minutes one sense takes to check.

## What each lever moves

Projected scores are the author's judgement, not a measurement.

| Aspect | Now | After the three levers | What 10 would take |
|---|:-:|:-:|---|
| Source data and headwords | 8 | 8 | Every suspected typo checked against the scan |
| Release and archiving | 8 | 9 | A yearly edition others cite by version |
| Translation pipeline | 7 | 8 | Measured error rate for every kind of entry |
| Automated checks | 7 | 8 | All important checks block a merge |
| Finished volume | 4 | 5 | All of PWG in Russian |
| Real users | 3 | 5 | Courses and other projects that depend on it |
| Editorial finish | 2 | 5 | A printed or fixed edition, approved throughout |
| Resilience | 2 | 2 | A second person who can run and release it alone |
| **Practical mean** | **5.1** | **6.3** | |
| Research honesty | 8 | 9 | Outside audit of the registers |
| Lexicographic depth | 7 | 7 | The sense structure accepted by other lexicographers |
| Benchmarks | 4 | 5 | Other teams report scores on them |
| Measurement validity | 4 | 7 | Human agreement for every published figure |
| Publications | 4 | 8 | Accepted papers in the field's main venues |
| Outside validation | 2 | 5 | An independent team repeats a main result |
| **Scientific mean** | **4.8** | **6.8** | |

Resilience does not move at all. It is the cheapest missing point: one other person making one release from the written instructions.

## The 500 headwords

List: [`core500.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/pwg_ru/core500/core500.tsv), built by [`build_core500.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/build_core500.py). Keys are SLP1 in PWG's own spelling; `dcs_lemma` shows the corpus form where it differs.

| Group | Headwords | Rule | Sense blocks |
|---|--:|---|--:|
| Verb roots (`v`) | 97 | Every verb in Leonchenko's all-period core | 2,653 |
| Pronouns and particles (`f`) | 75 | The most frequent in the Digital Corpus of Sanskrit | 1,096 |
| Nouns, adjectives, numerals (`n`) | 328 | The all-period core, then the most frequent words found in at least 5 of 7 periods | 4,821 |
| **Total** | **500** | | **8,570** |

- **Verbs are cut to size.** PWG prints prefixed verbs inside the root. The list takes the simple verb plus only the prefixed forms that are core words themselves, such as `gam` with `A`. That halves the job: 8,570 blocks instead of 16,981.
- **One genre does not decide.** The five-period rule keeps out words common only in medical texts or only in the epic.
- **A block is one numbered division** of a PWG entry (a `<div>` line, plus one per record). It approximates a sense and includes every homonym under the key.

### State of the 500

- Counted against the private translation store on 25-12-2026: 58 headwords have some Russian and 442 have none. Three rows in the whole store are human-approved.
- 57 of the 500 are missing from both existing 5,000-word priority queues. Many were lost because the queues matched corpus and PWG spellings exactly: `kar` (corpus `kf`), `darS` (`dfS`), `pitar` (`pitf`), `har` (`hf`), `Bar` (`Bf`). √kṛ is the most frequent verb in the corpus after `mad`, whose count is really the pronoun "I".
- Five lemmas found no usable PWG entry and are listed in the summary file: `kaScit`, `enad`, `nityam`, `pUrvam`, `tA`. None of them is a separate PWG headword with an article of its own.

### Size of the checking job

The speed is unknown until lever 1 measures it. At an assumed 2 minutes per block:

| Scope | Blocks | Hours |
|---|--:|--:|
| First 100 headwords by frequency | 2,403 | 80 |
| All 500 | 8,570 | 286 |

At 5 hours a week, 286 hours is about 57 weeks for one person.

## Recommended order

1. **2027, one month:** lever 1.
2. **Before or alongside it:** machine-translate the 442 missing headwords, so checking can start as soon as the speed is known.
3. **After it:** check and publish the first 100 headwords, then decide whether to do the other 400 the same way.
4. **From now on:** submit papers one at a time. The publication score moves with the first acceptance, not with the last submission.
5. **Any time:** have a second person make one release alone.

## Limits

- Corpus counts belong to a dictionary form, not to a sense or homonym. `mad` counts the pronoun, and `mad` in PWG also holds the verb.
- The list is a proposal. No Sanskritist has reviewed it.
- The store figure was counted once, outside this repository, because the store is private.

_Dr. Mārcis Gasūns_
