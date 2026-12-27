# Datasheet — Reverse Dictionary of Sanskrit (266,820-headword reverse index)

_Created: 27-12-2026 · Last updated: 27-12-2026_

Structured after Gebru et al., *Datasheets for Datasets* (2018/2021) — the
csl-observatory datasheet template. The companion Bender & Friedman data
statement is [`DATA_STATEMENT.md`](DATA_STATEMENT.md); the schema is
[`SCHEMA.md`](SCHEMA.md); the rights position is [`RIGHTS_LEDGER.md`](RIGHTS_LEDGER.md).

The released artifact is the master headword list `266820-reverse-Gasuns.txt`:
266,820 data lines, 4,135,335 bytes, SHA-256
`925e696f533d5a9607ea90fb71fae2d2e51d2cc3cb21f332c81cc43e150b9970`.
Snapshot: 2026-12-27. It is attached to the GitHub release
[`rd-v1.1.0`](https://github.com/gasyoun/SanskritLexicography/releases/tag/rd-v1.1.0)
and deposited at Zenodo (see *Distribution*).

## Motivation

- **Purpose.** A reverse (suffix-first, *rückläufiges*) index of Sanskrit
  headwords: words are sorted by their last letter, then penultimate, then
  antepenultimate, recursively. It supports word-formation and suffix research,
  finding words for a verse or rhyme ending, and identifying partial word-forms
  in damaged manuscripts — tasks a front-alphabetized dictionary cannot serve.
  It is the successor-in-scale to Wolfgang Schwarz's 1974 German reverse
  dictionary of Old Indic (~130,000 words).
- **Created by.** Compiled by Mārcis Gasūns. Reverse-sort algorithm:
  Dhaval Patel (`reverse15.php`, 2013). Statistical appendices: Anton
  Pilyuganov. Home: `SanskritLexicography/ReverseDictionary/`.
- **Funding / sponsor.** None.

## Composition

- **Instances.** One row is one Sanskrit headword: 266,820 rows, every
  `headword` textually unique (zero duplicate words, zero exact duplicate
  lines). Two columns, tab-separated.
- **Layers / provenance mix.** The single-letter `source_code` column marks the
  source dictionary the headword is attributed to. 12 codes occur:

  | `source_code` | Source | Rows |
  |---|---|---:|
  | *(empty)* | Böhtlingk & Roth, *PWK* (kürzere Fassung) + Schmidt *Nachträge* — the implicit default | 131,916 |
  | `M` | Monier-Williams, *A Sanskrit–English Dictionary* (1899) | 57,177 |
  | `A` | Apte, *The Practical Sanskrit-English Dictionary* (1957–59 rev.) | 21,081 |
  | `H` | Edgerton, *Buddhist Hybrid Sanskrit Grammar and Dictionary* (1953) | 12,552 |
  | `S` | Schmidt, *Nachträge* (1928) | 10,311 |
  | `G` | Böhtlingk & Roth, *Sanskrit-Wörterbuch* (PWG, 1855–75) | 7,551 |
  | `B` | Burnouf, *Dictionnaire classique sanscrit-français* (1866) | 6,851 |
  | `I` | Dīkshitar, *The Purana Index* (1951–55) | 6,714 |
  | `R` | *Shabda-Sagara Sanskrit-English Dictionary* | 6,620 |
  | `N` | Sørensen, *Index to the Names in the Mahabharata* (1904–14) | 3,551 |
  | `P` | Vettam Mani, *Puranic Encyclopaedia* (1979) | 1,919 |
  | `V` | Tarkavācaspati, *Vachaspatyam* (1873–84; 1969–70 reprint) | 577 |

  18 of the 30 declared bibliography codes never appear as a marked source
  (e.g. `T` Turner, `F` Stchoupak–Nitti–Renou, `Q` Kochergina, `Z` Mylius,
  `O` Pujol): their unique contribution is absorbed under a higher-priority or
  default code and is not distinguishable in the data.
- **Coverage.** ~30 source dictionaries, 1822–2005, spanning Vedic, Classical,
  Epic and Buddhist Hybrid Sanskrit. The compilation's source coverage stops at
  2005 (Cologne digitization and corrections after that are not reflected).
- **Source edition + page range.** Not applicable — the file is a bare lemma
  index; it carries no edition, page or locus field.
- **Fields.**

  | # | Field | Type | Description |
  |---|---|---|---|
  | 1 | `source_code` | one character, or empty | Marked non-default source letter (see table). Empty = the implicit PWK default. |
  | 2 | `headword` | string | IAST transliteration, stem form (nominal endings stripped; verbs as roots with prefix attached). |

- **Labels.** The `source_code` axis is human editorial: the highest-priority
  source among those attesting the word (PWK default; other sources are marked
  only when the word is *not* in PWK). It is a priority label, not complete
  provenance.
- **Sampling.** Full population of the compiled merge, not a sample. Roughly
  20,000 inflected "false" forms were manually excluded during compilation.
- **Sensitive data.** None — headwords and source letters only.

## Encoding & Transliteration Regime

- **Character encoding.** UTF-8 **with a leading BOM** (`EF BB BF`), Unicode
  NFC on all 266,820 lines, CRLF line endings except the final line (no line
  terminator at all). One tab per line, exactly two columns.
- **Script / romanization.** IAST transliteration throughout, not Devanagari.
  The compilation writes ś as legacy `ç` (40,029 occurrences across 37,598
  headwords; `ś` occurs zero times) — carried verbatim from the source
  compilation.
- **Residue.** 99 headwords show encoding residue carried verbatim, not
  silently repaired: 26 contain HTML-entity fragments (`&tod;` in 25,
  `&dcirc;` in 1), 69 mix Devanagari characters, 4 carry `$` (e.g.
  `aṅ&tod;ḍḥ`, `atitॄ`, `aḍo$kṣa`); a further 63 rows carry `L` (25), `|` (23),
  a digit (12), `ṉ` (2) or `:` (1). Counts recomputed 27-12-2026 by
  [`tools/revdict_release_verify.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/tools/revdict_release_verify.py).
- **Conversion provenance.** No transliteration conversion is applied; the
  headwords are as compiled. The error class is described in `DATA_STATEMENT.md`
  and `SCHEMA.md`.

## Collection Process

- **How.** Manual editorial merge of ~30 printed dictionaries: headword
  extraction per source, editorial rulings on sandhi-final ambiguity, homonym
  handling and which inflected forms to strip, then reverse sort
  (`reverse15.php`). Not algorithmically reproducible end-to-end.
- **Who.** Mārcis Gasūns (compilation, editorial rulings); Dhaval Patel
  (reverse-Devanagari sort algorithm); Anton Pilyuganov (statistical appendices).
- **Timeframe.** Compiled through the 2010s; coverage of source dictionaries
  stops at 2005. Earlier drafts (250,026; 255,882 headwords) are superseded and
  kept only as historical snapshots.

## Preprocessing, Cleaning, and Labeling

- Sort order: final letter → penultimate letter → antepenultimate, recursively
  (a true suffix-reverse order, not a string reversal) — rulebook
  [`Состав и строй словаря.mdx`](%D0%A1%D0%BE%D1%81%D1%82%D0%B0%D0%B2%20%D0%B8%20%D1%81%D1%82%D1%80%D0%BE%D0%B9%20%D1%81%D0%BB%D0%BE%D0%B2%D0%B0%D1%80%D1%8F.mdx) §1–§10.
- Normalization to stem form (prātipadika); verbs cited as roots.
- The 2018 errata sheet ("typos we didn't get to") was checked row by row in
  07-2026 against the canonical list: every checkable word-level row already
  reads the corrected form; one addition (`parivart`) is absent and was not
  inserted (editorial call outside that pass's remit). No changes were applied.
- No per-row human/LLM label exists beyond `source_code`; there is no gold
  sample, κ or per-class P/R/F1 — no labeled evaluation axis.

## Known Gaps & Label-Quality State

- **Not rebuildable.** The merge is a manual editorial compilation; no script
  reproduces it from public inputs. The released file itself is therefore the
  data (and is hashed in [`SHA256SUMS`](SHA256SUMS)).
- **Unmarked source overlap.** 18 declared source codes never appear; those
  sources' unique contributions cannot be isolated from the merged list (this
  is why a "PD-only" subset cannot be certified — see [`RIGHTS_LEDGER.md`](RIGHTS_LEDGER.md)).
- **Rights residue.** 14,471 lines (5.4%) are from still-in-copyright sources
  and remain in the list by ruling; see [`LICENSE-DATA.md`](LICENSE-DATA.md).
- **Encoding residue** (99 headwords; see above) — kept verbatim.
- **Currency gap.** Source coverage stops at 2005; no check against later
  Cologne corrections has been run.
- **No glosses.** The list carries no senses, definitions or grammar tags.
- **Draft growth unexplained.** Why the list grew 250,026 → 255,882 → 266,820
  between drafts is not established (a Devanagari→IAST pass over the earlier
  draft would be needed).

## Uses

- **Intended.** Suffix-pattern search and word-formation research; verse/rhyme
  composition (word-ending lookup); restoring partial word-forms from damaged
  manuscripts; cross-dictionary headword comparison; a canonical-key-style
  suffix index over Sanskrit lemmas.
- **Caveats.** `source_code` is a priority label, not full provenance; do not
  read per-code counts as dictionary coverage. The file is a bare index — no
  meanings, no grammatical analysis. Headwords are not normalised to any
  computational key (this is IAST, not SLP1).
- **Discouraged.** Do not use it as a dictionary or a parse source; do not
  treat the list as a PD-only certification; do not silently strip the BOM or
  the `ç` convention without recording the change.

## Distribution

- **Where.** GitHub release
  [`rd-v1.1.0`](https://github.com/gasyoun/SanskritLexicography/releases/tag/rd-v1.1.0)
  (asset `266820-reverse-Gasuns.txt`) and the Zenodo deposit (concept DOI
  10.5281/zenodo.25676632; version DOI 10.5281/zenodo.25676633). The bytes are
  identical in both places, hash-listed in [`SHA256SUMS`](SHA256SUMS).
- **Data license.** [`LICENSE-DATA.md`](LICENSE-DATA.md) — no copyright
  asserted over third-party headwords; public-domain majority with a stated
  in-copyright lower bound (5.4%) and an unmeasured residue; published openly
  per the 19-07-2026 ruling. Zenodo license field: `other-open`.
- **Code license.** MIT (`../LICENSE`), separate from the data.
- **Splits.** None.

## Maintenance and Reproduction

- **Maintainer.** Mārcis Gasūns, `SanskritLexicography/ReverseDictionary/`.
- **Updates.** Fixed first public release; no scheduled cadence. Any change to
  the master list is a content edit (human-gated) and must re-run the checksum
  and bump the release.
- **Automated pipeline.** None — the compilation is manual. Only the sort
  algorithm ([`reverse15.php`](reverse15.php)) and the verification checks are
  scripted.
- **Human-gated validation.** Adding or correcting a headword; re-cutting the
  release; any change to the rights statement.

_Dr. Mārcis Gasūns_
