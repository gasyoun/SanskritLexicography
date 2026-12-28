_Created: 14-08-2026 · Last updated: 28-12-2026_

# Datasheet — PWG TM canonical v1 four-format pack

Filled from the
[csl-observatory DATASHEET_TEMPLATE](https://github.com/sanskrit-lexicon/csl-observatory/blob/main/docs/DATASHEET_TEMPLATE.md)
for release `pwg-tm-canonical-v1.1.0`. Sibling of
[TRANSLATION_MEMORY_DATASHEET.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/TRANSLATION_MEMORY_DATASHEET.md)
(H215 Sa→Ru corpus TM). This sheet covers **only** the 2,544-record PWG
German→Russian publication TM.

## Motivation

- **Purpose.** Make the migrated canonical scholarly JSONL citable as
  interchange: TMX 1.4b, TEI Lex-0, OntoLex-Lemon/vartrans/PROV-O, with a
  zero-loss field ledger.
- **Who created it.** Mārcis Gasūns (Sanskrit Lexicon project). Exporters are
  deterministic (Grok 4.6 `grok-4.6`, H2685). Underlying cards were machine
  translated (Claude Sonnet family) and migrated losslessly (H2683).
- **Funding.** No external grant.

## Composition

- **Instances.** One publication record = one PWG headword card or exact
  fragment: German source string, Russian rendering, stable IDs, provenance,
  rights, supersession.
- **Count.** 2,544 (2,343 exact-card + 201 exact-fragment): 2,120 from PWG, 279
  from PW, 89 from SCH, 56 from PWKVN. 1,074 TEI/OntoLex
  entries after grouping by `entry_id`.
- **Encoding.** SLP1 + IAST locators; German and Russian as UTF-8 with PWG
  markup (`<ls>`, `{#…#}`, `{%…%}`) preserved.
- **Is this a sample?** Yes of PWG as a dictionary (2,343 cards against 98,639
  indexed headwords).
- **Missing / withheld.** 78 cards with German text from the Halle
  *Nachtragswörterbuch* (NWS), for which no licence statement is on file; 20 cards our
  own runs refuse to reuse; 16 fragments not found in the store; 1 card with a damaged
  placeholder ([ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_REPUBLISH_2026-12-28/ledger.json)). Wave-1 655,332 promoted fragments are withheld from
  this pack because the independent 400-row gate failed the serious-error
  floor (2.5% > 1%). Coverage is in [coverage.json](coverage.json).
- **Sensitive data.** None. No reviewer names, emails, or student records.

## Collection process

- **Source edition.** Böhtlingk–Roth, *Sanskrit-Wörterbuch* (PWG), St.
  Petersburg 1855–1875, and the supplements PW, SCH and PWKVN, all in the digital
  edition of the Cologne Digital Sanskrit Dictionaries ([csl-orig](https://github.com/sanskrit-lexicon/csl-orig/tree/master/v02),
  read-only). Checked 24-12-2026: 9,611 of the 9,798 German fragments of 12 or more
  characters match the same headword in the Cologne file.
- **How obtained.** Existing publication JSONL
  (`release/translation_memory/translation_memory.ru.publication.jsonl`)
  wrapped by
  [`pwg_tm_migrate_v1.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_migrate_v1.py)
  without changing source/Russian strings or hashes. That JSONL is rebuilt from the
  live translation store by [`pwg_tm_republish.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_republish.py).
- **Who collected.** Project pipeline; no crowd annotators on this pack.
- **Timeframe.** Publication TM harvested 2026; canonical wrap 13-08-2026;
  interchange export 14-08-2026 (v1.0.0), 24-12-2026 (v1.0.1, v1.0.2) and
  28-12-2026 (v1.1.0).

## Preprocessing / known gaps

- v1.0.0 and v1.0.1 were labelled CC BY 4.0. That label was wrong; see Distribution.
- v1.0.0 had 609 unresolved `{T<n>}` placeholders in 79 records. v1.0.1 restores
  them from the repaired store, the fragments' own German text and the PWG source
  line, without a model call
  ([ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_PLACEHOLDER_RESTORE_2026-12-23/ledger.json)).
- **Quality.** An independent check of 400 random senses failed: fidelity 91.75%
  (target 98%), equivalence 95.5% (target 95%), serious errors 2.75% (limit 1%).
  Most fidelity failures are lost markup. [Result](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/pack_gate_2026-12-28/PACK_GATE_VERDICT.md).
- The Russian matches the translation store of 28-12-2026. Versions up to v1.0.2 used
  the export of 04-07-2026.
- 1,203 records have `sense_alignment=unresolved` (multi-sense cards). That
  is preserved, not invented.
- Some Russian targets equal the German (e.g. `<ab>dass.</ab>`). That is
  attested identity, not a drop.
- 2,543 records are `legacy_promoted` / `machine_exact` and one is
  `reviewed_exact`. This is not a human gold cut.

## Uses

- **Intended.** Scholarly reuse, CAT/TM interchange, LLOD federation on the
  `https://w3id.org/sanskrit-lexicon/repwg/tm/` spine, audit of the canonical
  store.
- **Not intended.** Do not quote the Russian as an authority without checking the
  German. Do not treat Wave-1 5,000-key drafts as published green
  data. Do not treat this pack as a complete PWG.

## Distribution

- **Licence.** [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/), following the headers of the Cologne
  files (PWG, PW, SCH: CC BY-NC-SA 3.0; PWKVN: CC BY 4.0). Commercial reuse is not
  covered.
  See [LICENSE-DATA](LICENSE-DATA).
- **How to get it.** GitHub Release `pwg-tm-canonical-v1.1.0` on
  [gasyoun/SanskritLexicography](https://github.com/gasyoun/SanskritLexicography).
  Rebuild locally with `python src/pwg_tm_release.py`.
- **DOI.** Concept [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)
  (cite this). It opens v1.0.2, because v1.1.0 is on GitHub only. Version 1.0.2
  [10.5281/zenodo.25591163](https://doi.org/10.5281/zenodo.25591163). Version 1.0.1
  [10.5281/zenodo.25588797](https://doi.org/10.5281/zenodo.25588797). Version 1.0.0
  [10.5281/zenodo.21932901](https://doi.org/10.5281/zenodo.21932901).
  Verified 14-08-2026 for v1.0.0: concept and version DOI resolve to that pack (title + 12 files, including
  the four interchange files at the frozen byte sizes). Distinct from the
  repository software DOI [10.5281/zenodo.21306715](https://doi.org/10.5281/zenodo.21306715).
- **Maintenance.** RussianTranslation pipeline; issues on the repo.

_Dr. Mārcis Gasūns_
