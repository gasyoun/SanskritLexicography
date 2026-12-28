_Created: 28-12-2026 · Last updated: 28-12-2026_

# How to improve the PWG translation memory

**Short answer:** stop reusing whole entries and start reusing glosses. Build a reviewed German→Russian gloss table, beginning with the 500 most frequent glosses. Before that, republish the pack from the live store and give it the quality check it has never had.

This covers the German→Russian memory for PWG. The separate Sanskrit→Russian corpus memory was not examined.

> **Progress, 28-12-2026.** Step 1 is done: the pack was rebuilt from the live store as v1.1.0 (2,544 records). Step 2 is done, and the pack [failed](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/pack_gate_2026-12-28/PACK_GATE_VERDICT.md): fidelity 91.75%, equivalence 95.5%, serious errors 2.75%. The decision below has been made. The measurements in this document describe the pack before the rebuild.

## What the measurements show

| Question | Result |
|---|---|
| How often does a whole PWG entry repeat? | 6 of 123,366, so whole-entry reuse only helps when the same entry is run again |
| How often does a gloss (the German text inside `{%…%}`) repeat? | 65,882 of 192,763 occurrences (34.2%) repeat an earlier one |
| Which glosses repeat? | One word: 69.0%. Two words: 32.2%. Three to five: 18.9%. Six or more: 3.3% |
| How much would a table of the most frequent glosses cover? | Top 500: 10.3%. Top 1,000: 13.9%. Top 5,000: 26.3% |
| How much of the untranslated part does our existing Russian cover? | 6,444 of 183,365 gloss occurrences (3.5%) |
| Is the existing Russian consistent? | No. Of 1,879 German glosses translated at least twice, 1,234 (66%) have more than one Russian version |
| How much has a person reviewed? | 5 of 11,516 rows in the live store; none of the 2,376 published records is marked as human-reviewed |
| Is the published pack current? | No. 3,261 of 10,871 senses differ from the live store: 732 in wording, 1,262 in gloss markers, 1,267 in spelling or punctuation |

Some of the 66% is legitimate: *schlagen* is «бить» in one place and «пускать» in another. Much is only drift, such as «считать за, принимать за» next to «считать за / принимать за». The table has to separate the two.

The percentages are upper limits. A repeated gloss saves work only if its Russian is safe without context.

## What to do, in order

1. **Republish the pack from the live store.**
   - The text was exported on 04-07-2026. The later releases repaired placeholders and the licence, but did not refresh the translations.
   - In the pack, 2,857 of 8,637 rows with a German gloss have no gloss marker in the Russian, so no gloss pair can be taken from them. In the store the figure is 1,079 of 8,737.
   - Keep the 16 Halle cards out and the licence as in v1.0.2. Add a check that fails when the pack is older than the store.

2. **Run the 400-item quality check on that pack.**
   - The published records are marked "not applicable" for the independent check. The checks so far were run on larger generated sets, and those failed.
   - Report untranslated items separately. In the last run (24-08-2026), 133 of the 400 were empty by design and counted as failures. On the 267 translated items, fidelity was 97.0% (target 98%), equivalence 91.0% (target 95%) and serious errors 1.12% (limit 1%).

3. **Build the reviewed gloss table. This is the main gain.**
   - Give each German gloss one Russian rendering and a label: *safe anywhere*, *depends on context*, or *never reuse*.
   - Only *safe anywhere* rows fill text automatically. The others are shown to the translator as suggestions.
   - Start with the 500 most frequent, then the 1,234 conflicting ones, then extend towards 5,000.
   - The generator already accepts such a table for offline proposals (`--glossary`, two columns, exact match). The label and the reviewer's name need to be added.
   - This replaces the growing list of forbidden words, which cannot catch content words: *thun* ("to do") came back as «класть» ("to put").

4. **Fix the German connecting phrases outside glosses.**
   - The memory does not treat them as units, so they get translated by guesswork.
   - Example: *st. dessen* ("instead of this") occurs in 9 store rows and is wrong in 7, as «чей», «является» or «которого».
   - A short table of fixed phrases, applied before translation, would handle these. Correcting existing rows is a separate, gated store write.

5. **Re-test similar-match suggestions on a proper sample.**
   - The only live test had 9 items. Quality rose from 0.59 to 0.80, but tokens doubled and the gain was mostly in recurring formulas.
   - Use at least 300 items, and count serious errors and cost for each type of text.

## What not to do

- **Do not start the next 5,000 headwords yet.** The errors above would be copied into them.
- **Do not work on whole-entry matching.** A hold-out test on 60 entries found no reuse between cards ([H4119](https://github.com/gasyoun/SanskritLexicography/pull/2080)), and the counts above explain why.
- **Do not take the most frequent existing Russian as correct.** Almost none of it has been reviewed.

## Decision: who approves the first 500 glosses

**Decided by a human on 28-12-2026: two independent models approve, and a person sees only their disagreements.**

What the pack check says about this choice: two models judging 400 senses separately disagreed on 54 (13.5%). At that rate a person would see about 70 of the 500 glosses. The risk named below remains, so a small sample of agreed glosses should also be read by a person.

The options were:

- **A person approves all 500 (recommended at the time).** Models prepare the renderings and labels with PWG examples. These rows are reused most, so one mistake spreads furthest. It costs reviewer time.
- **Two independent models approve, and a person sees only disagreements.** This takes less reviewer time, but an error both models share goes through unseen.



## Evidence

- Script: [tm_reuse_ceiling.py](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/tm_reuse_ceiling.py) (read-only). Output: [TM_REUSE_CEILING_2026-12-28.json](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/reports/TM_REUSE_CEILING_2026-12-28.json).
- Inputs: `csl-orig` `pwg.txt` at `05025df`; live store, 11,516 rows, sha256 `00c31c17…bb081e`. "Untranslated" means the headword has no row in the store.
- Gloss pairs are matched by position, only in rows where German and Russian have the same number of glosses. The pairs themselves were not checked for correctness.
- The *st. dessen* rows were found by search and read by hand.
- Earlier results: [last quality check](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/wave3_receipt/WAVE3_GATE_VERDICT.md), [suggestion test](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/pwg_ru/PWG_TM_SEMANTIC_QE_RETRIEVAL_W2_14-08-2026.md), [standing decisions](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/TRANSLATION_MEMORY_DECISIONS.md), [FINDINGS §590](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md).

Claude Opus 5.6 (`claude-opus-5-6`)

_Dr. Mārcis Gasūns_
