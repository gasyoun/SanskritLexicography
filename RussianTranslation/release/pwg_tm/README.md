_Created: 14-08-2026 · Last updated: 28-12-2026_

# PWG TM canonical v1 — four-format FAIR pack (H2685)

Immutable interchange pack for **2,544** machine-translated German→Russian
translation-memory records (2,343 exact cards + 201 exact fragments) from the
Petersburg dictionary (PWG) and its supplements. Canonical
JSONL is the source; TMX 1.4b, TEI Lex-0 and OntoLex-Lemon/vartrans/PROV-O are
derived. Rebuild with
[`src/pwg_tm_release.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_release.py).

> **This pack failed its quality check.** In a random sample of 400 senses, 2.75%
> had a serious error (limit 1%) and 91.75% were fully faithful (target 98%).
> Check the Russian against the German before relying on it.
> [Result](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/pack_gate_2026-12-28/PACK_GATE_VERDICT.md).
>
> **New in v1.1.0:** the Russian is taken from the current translation store
> instead of the export of 04-07-2026. 188 cards are new, and 20 records that could
> not be confirmed in the store or may not be reused are gone
> ([ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_REPUBLISH_2026-12-28/ledger.json)).
>
> **Do not use v1.0.0 or v1.0.1.** They were labelled CC BY 4.0, which the Cologne
> source files do not allow, and v1.0.0 has 609 unresolved placeholders. v1.0.2 has the
> right licence but older Russian, and was never quality-checked.

## Formats

| File | Role | SHA-256 (see [SHA256SUMS](SHA256SUMS)) |
|---|---|---|
| `canonical.v1.jsonl` | lossless store | `6e01116d796cab3206ad4959d8d817fcf03b169bcfbdb26ed012833b37d454ab` |
| `pwg_tm.de-ru.tmx` | TMX 1.4b | `8d63beb840eb7fb3ea5c2933078657527c0c2ab8ddbf77eda23f2571215941a5` |
| `pwg_tm.tei.lex0.xml` | TEI Lex-0 | `d509e2d8f8ad8a3c86d0b8d88232cc371a592cc71f961009cad1928af6e93d06` |
| `pwg_tm.ontolex.ttl` | OntoLex + vartrans + PROV-O | `e2d5b8740abfd58c9e4a63572a2c1f041ff03e784b14af5ff21d2de64eb9eb9d` |

The four binaries are gitignored (regenerable). GitHub Release
[`pwg-tm-canonical-v1.1.0`](https://github.com/gasyoun/SanskritLexicography/releases/tag/pwg-tm-canonical-v1.1.0) carries the bytes. Tracked here:
[manifest.json](manifest.json), [coverage.json](coverage.json),
[loss_ledger.json](loss_ledger.json), [SHA256SUMS](SHA256SUMS),
[DATASHEET.md](DATASHEET.md), [CITATION.cff](CITATION.cff),
[LICENSE-DATA](LICENSE-DATA).

## Coverage denominators (do not collapse)

| Denominator | Value |
|---|---|
| Publication records in this pack | **2,544**, all lossless (78 cards with Halle text left out) |
| Independent check of this pack, n=400 | fidelity 91.75% · equivalence 95.5% · serious error **2.75%** ([failed](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/pack_gate_2026-12-28/PACK_GATE_VERDICT.md)) |
| Indexed PWG headwords | 98,639 (94,074 unique k1) |
| Wave-1 frozen queue | 5,000 unique k1 (`f024ec4b0b2e58f7…`) |
| Wave-1 fragments accounted | 753,111 / 753,111 |
| Wave-1 promoted / quarantine | 655,332 / 97,779 |
| Wave-1 independent n=400 | fidelity 99.5% · equivalence 95.5% · serious error **2.5%** (floor fail) |

Wave-1 promoted fragments are **not** in the four files. They stay
in the H2684 receipt as evidence, not as a published interchange.

## Rights

- **Licence of the pack: [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/).** Reuse needs credit, must be
  non-commercial, and adaptations must carry the same licence.
- The German text is that of the digital edition of the Cologne Digital Sanskrit
  Dictionaries ([csl-orig](https://github.com/sanskrit-lexicon/csl-orig/tree/master/v02)), not a new transcription of the print. The
  printed dictionaries are old enough to be public domain; the digital edition
  carries its own terms, stated per dictionary in its header file:

| Layer | Records | Stated licence | Stated copyright |
|---|---:|---|---|
| PWG | 2,120 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| PW | 279 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| SCH | 89 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| PWKVN | 56 | CC BY 4.0 | © 2022 Thomas Malten |

- Every record names its layer and that layer's licence in `rights`.
- The Russian text is this project's own machine translation of that German text.
- See [LICENSE-DATA](LICENSE-DATA).

DOI:
**concept** [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)
(cite this; it opens v1.0.2 because v1.1.0 is on GitHub only) · version 1.0.2
[10.5281/zenodo.25591163](https://doi.org/10.5281/zenodo.25591163) ·
version 1.0.1
[10.5281/zenodo.25588797](https://doi.org/10.5281/zenodo.25588797) ·
version 1.0.0
[10.5281/zenodo.21932901](https://doi.org/10.5281/zenodo.21932901).
This is a **dataset** DOI, not the repository software concept
[10.5281/zenodo.21306715](https://doi.org/10.5281/zenodo.21306715).
For v1.0.2, the four interchange files are identical on GitHub and Zenodo.

## Prove

```text
python src/pwg_tm_migrate_v1.py --verify
python src/build_tmx.py validate release/pwg_tm/pwg_tm.de-ru.tmx
python src/export_pwg_tm_tei.py --validate
python src/export_pwg_tm_ontolex.py --validate-shacl
python src/pwg_tm_export_loss.py --all-formats --canonical release/pwg_tm/canonical.v1.jsonl
```

28-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.1.0: 2,544 TMX units; 1,074 TEI entries /
2,544 senses; **0** unaccounted scholarly fields (162,816 checks); 0 placeholders.

24-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.0.2: 2,376 TMX units; 948 TEI entries /
2,376 senses; **0** unaccounted scholarly fields (152,064 checks); 0 placeholders; no
Halle record in any of the four files.

24-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.0.1: 2,392 TMX units; 948 TEI entries /
2,392 senses; **0** unaccounted scholarly fields (153,088 checks); 0 placeholders.

14-08-2026 (Grok 4.6 `grok-4.6`), v1.0.0: 2,392 TMX units; 953 TEI entries / 2,392
senses; SHACL pass; **0** unaccounted scholarly fields (153,088 checks).

_Dr. Mārcis Gasūns_
