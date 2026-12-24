_Created: 14-08-2026 · Last updated: 24-12-2026_

# PWG TM canonical v1 — four-format FAIR pack (H2685)

_Created: 14-08-2026 · Last updated: 14-08-2026 (Zenodo concept 10.5281/zenodo.21932900)_

Immutable interchange pack for **2,376** publication-grade German→Russian
translation-memory records (2,159 exact cards + 217 exact fragments) from the
Petersburg dictionary (PWG) and its supplements. Canonical
JSONL is the source; TMX 1.4b, TEI Lex-0 and OntoLex-Lemon/vartrans/PROV-O are
derived. Rebuild with
[`src/pwg_tm_release.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_release.py).

> **Use v1.0.2.** Its licence is **CC BY-NC-SA 3.0**, the licence stated in the
> Cologne files that the German text comes from. v1.0.0 and v1.0.1 were labelled
> CC BY 4.0, which those files do not allow. v1.0.2 also leaves out 16 cards whose
> German text is from the Halle *Nachtragswörterbuch*, for which no licence
> statement is on file. The text of the other 2,376 records is the same as in v1.0.1.
>
> v1.0.0 has one more defect: 609 unresolved `{T<n>}` placeholders in 79 records,
> restored in v1.0.1 (#1987,
> [ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_PLACEHOLDER_RESTORE_2026-12-23/ledger.json)).
> The Zenodo version DOIs of v1.0.0 and v1.0.1 still lead to the old files.

## Formats

| File | Role | SHA-256 (see [SHA256SUMS](SHA256SUMS)) |
|---|---|---|
| `canonical.v1.jsonl` | lossless store | `bfa7d39d3f73809aadf1a794a55fa00448bb24842e27acef6e3eb5e4a93da654` |
| `pwg_tm.de-ru.tmx` | TMX 1.4b | `6ad52665dc2215ffa316c96a5f71915f7c286c6eacf520896de62fd22638600b` |
| `pwg_tm.tei.lex0.xml` | TEI Lex-0 | `dece0e53f329694a7c968d24a3ac53e3a57b41eeeb3f01f23ef2f6ac3c2c003f` |
| `pwg_tm.ontolex.ttl` | OntoLex + vartrans + PROV-O | `642889f0abb38a98009105105bd44df352ded006f5fa20e785429f0209f9ced6` |

The four binaries are gitignored (regenerable). GitHub Release
[`pwg-tm-canonical-v1.0.2`](https://github.com/gasyoun/SanskritLexicography/releases/tag/pwg-tm-canonical-v1.0.2) carries the bytes. Tracked here:
[manifest.json](manifest.json), [coverage.json](coverage.json),
[loss_ledger.json](loss_ledger.json), [SHA256SUMS](SHA256SUMS),
[DATASHEET.md](DATASHEET.md), [CITATION.cff](CITATION.cff),
[LICENSE-DATA](LICENSE-DATA).

## Coverage denominators (do not collapse)

| Denominator | Value |
|---|---|
| Publication records in this pack | **2,376 of 2,392** (16 Halle cards left out), all lossless |
| Indexed PWG headwords | 98,639 (94,074 unique k1) |
| Wave-1 frozen queue | 5,000 unique k1 (`f024ec4b0b2e58f7…`) |
| Wave-1 fragments accounted | 753,111 / 753,111 |
| Wave-1 promoted / quarantine | 655,332 / 97,779 |
| Wave-1 independent n=400 | fidelity 99.5% · equivalence 95.5% · serious error **2.5%** (floor fail) |

Wave-1 promoted fragments are **not** in the four-format green files. They stay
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
| PWG | 2,089 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| PW | 211 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| SCH | 39 | CC BY-NC-SA 3.0 | © 2014 The Sanskrit Library and Thomas Malten |
| PWKVN | 37 | CC BY 4.0 | © 2022 Thomas Malten |

- Every record names its layer and that layer's licence in `rights`.
- The Russian text is this project's own machine translation of that German text.
- See [LICENSE-DATA](LICENSE-DATA).

DOI:
**concept** [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)
(cite this) · **version 1.0.2**
[10.5281/zenodo.25591163](https://doi.org/10.5281/zenodo.25591163) ·
version 1.0.1
[10.5281/zenodo.25588797](https://doi.org/10.5281/zenodo.25588797) ·
version 1.0.0
[10.5281/zenodo.21932901](https://doi.org/10.5281/zenodo.21932901).
This is a **dataset** DOI, not the repository software concept
[10.5281/zenodo.21306715](https://doi.org/10.5281/zenodo.21306715).
The four interchange files are identical on GitHub and Zenodo.

## Prove

```text
python src/pwg_tm_migrate_v1.py --verify
python src/build_tmx.py validate release/pwg_tm/pwg_tm.de-ru.tmx
python src/export_pwg_tm_tei.py --validate
python src/export_pwg_tm_ontolex.py --validate-shacl
python src/pwg_tm_export_loss.py --all-formats --canonical release/pwg_tm/canonical.v1.jsonl
```

24-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.0.2: 2,376 TMX units; 948 TEI entries /
2,376 senses; **0** unaccounted scholarly fields (152,064 checks); 0 placeholders; no
Halle record in any of the four files.

24-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.0.1: 2,392 TMX units; 948 TEI entries /
2,392 senses; **0** unaccounted scholarly fields (153,088 checks); 0 placeholders.

14-08-2026 (Grok 4.6 `grok-4.6`), v1.0.0: 2,392 TMX units; 953 TEI entries / 2,392
senses; SHACL pass; **0** unaccounted scholarly fields (153,088 checks).

_Dr. Mārcis Gasūns_
