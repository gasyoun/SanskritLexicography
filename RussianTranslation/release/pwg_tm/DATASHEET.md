_Created: 14-08-2026 · Last updated: 24-12-2026_

# Datasheet — PWG TM canonical v1 four-format pack

_Created: 14-08-2026 · Last updated: 14-08-2026 (DOI minted)_

Filled from the
[csl-observatory DATASHEET_TEMPLATE](https://github.com/sanskrit-lexicon/csl-observatory/blob/main/docs/DATASHEET_TEMPLATE.md)
for release `pwg-tm-canonical-v1.0.2`. Sibling of
[TRANSLATION_MEMORY_DATASHEET.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/TRANSLATION_MEMORY_DATASHEET.md)
(H215 Sa→Ru corpus TM). This sheet covers **only** the 2,376-record PWG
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
- **Count.** 2,376 (2,159 exact-card + 217 exact-fragment): 2,089 from PWG, 211
  from PW, 39 from SCH, 37 from PWKVN. 948 TEI/OntoLex
  entries after grouping by `entry_id`.
- **Encoding.** SLP1 + IAST locators; German and Russian as UTF-8 with PWG
  markup (`<ls>`, `{#…#}`, `{%…%}`) preserved.
- **Is this a sample?** Yes of PWG as a dictionary (2.2% of 98,639 indexed
  headwords). The current publication TM has
  2,392 records; 16 are left out here (next point).
- **Missing / withheld.** 16 cards with German text from the Halle
  *Nachtragswörterbuch* (NWS), for which no licence statement is on file. Wave-1 655,332 promoted fragments are withheld from
  this green pack because the independent 400-row gate failed the serious-error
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
  without changing source/Russian strings or hashes.
- **Who collected.** Project pipeline; no crowd annotators on this pack.
- **Timeframe.** Publication TM harvested 2026; canonical wrap 13-08-2026;
  interchange export 14-08-2026 (v1.0.0) and 24-12-2026 (v1.0.1, v1.0.2).

## Preprocessing / known gaps

- v1.0.0 and v1.0.1 were labelled CC BY 4.0. That label was wrong; see Distribution.
- v1.0.0 had 609 unresolved `{T<n>}` placeholders in 79 records. v1.0.1 restores
  them from the repaired store, the fragments' own German text and the PWG source
  line, without a model call
  ([ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_PLACEHOLDER_RESTORE_2026-12-23/ledger.json)).
- The Russian text is the publication export of 04-07-2026. Some senses have newer
  wording in the project store: 279 of the 938 senses in the 69 cards compared on
  23-12-2026.
- 1,138 records have `sense_alignment=unresolved` (multi-sense cards). That
  is preserved, not invented.
- Some Russian targets equal the German (e.g. `<ab>dass.</ab>`). That is
  attested identity, not a drop.
- Label quality of the 2,376 is `legacy_promoted` / `machine_exact`, not a
  human gold cut.

## Uses

- **Intended.** Scholarly reuse, CAT/TM interchange, LLOD federation on the
  `https://w3id.org/sanskrit-lexicon/repwg/tm/` spine, audit of the canonical
  store.
- **Not intended.** Do not treat Wave-1 5,000-key drafts as published green
  data. Do not treat this pack as a complete PWG.

## Distribution

- **Licence.** [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/), following the headers of the Cologne
  files (PWG, PW, SCH: CC BY-NC-SA 3.0; PWKVN: CC BY 4.0). Commercial reuse is not
  covered.
  See [LICENSE-DATA](LICENSE-DATA).
- **How to get it.** GitHub Release `pwg-tm-canonical-v1.0.2` on
  [gasyoun/SanskritLexicography](https://github.com/gasyoun/SanskritLexicography).
  Rebuild locally with `python src/pwg_tm_release.py`.
- **DOI.** Concept [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)
  (cite this). Version 1.0.2
  [10.5281/zenodo.25591163](https://doi.org/10.5281/zenodo.25591163). Version 1.0.1
  [10.5281/zenodo.25588797](https://doi.org/10.5281/zenodo.25588797). Version 1.0.0
  [10.5281/zenodo.21932901](https://doi.org/10.5281/zenodo.21932901).
  Verified 14-08-2026 for v1.0.0: concept and version DOI resolve to that pack (title + 12 files, including
  the four interchange files at the frozen byte sizes). Distinct from the
  repository software DOI [10.5281/zenodo.21306715](https://doi.org/10.5281/zenodo.21306715).
- **Maintenance.** RussianTranslation pipeline; issues on the repo.

_Dr. Mārcis Gasūns_
