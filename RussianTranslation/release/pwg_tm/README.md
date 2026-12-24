_Created: 14-08-2026 · Last updated: 24-12-2026_

# PWG TM canonical v1 — four-format FAIR pack (H2685)

_Created: 14-08-2026 · Last updated: 14-08-2026 (Zenodo concept 10.5281/zenodo.21932900)_

Immutable interchange pack for the **2,392** publication-grade PWG German→Russian
translation-memory records (2,175 exact cards + 217 exact fragments). Canonical
JSONL is the source; TMX 1.4b, TEI Lex-0 and OntoLex-Lemon/vartrans/PROV-O are
derived. Rebuild with
[`src/pwg_tm_release.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_tm_release.py).

> **Use v1.0.1, not v1.0.0 (#1987).** In v1.0.0, 79 of the 2,392 records contain
> unresolved `{T<n>}` placeholders (609 in total) inside nested fields. v1.0.1
> (24-12-2026) has them all restored; the text of the other 2,313 records is
> unchanged. Evidence per field:
> [ledger](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/docs/evidence/PWG_TM_PLACEHOLDER_RESTORE_2026-12-23/ledger.json).
> The Zenodo version DOI of v1.0.0 still leads to the old files.

## Formats

| File | Role | SHA-256 (see [SHA256SUMS](SHA256SUMS)) |
|---|---|---|
| `canonical.v1.jsonl` | lossless store | `5a80da1b397fa9daae7bd767352d958ec74159eb620f1ecc80e10400535e304a` |
| `pwg_tm.de-ru.tmx` | TMX 1.4b | `77a69e82794d199d36c4a74136c222b99a1d71af043216c16b240587a9a7b238` |
| `pwg_tm.tei.lex0.xml` | TEI Lex-0 | `346a6efc0907c2eff708cea1f7f4fd7aade5284aea09d9c65b652f10903e4d6d` |
| `pwg_tm.ontolex.ttl` | OntoLex + vartrans + PROV-O | `0fb39329e9665df682931af3313c88c2940c4950371a151e73014633817077f3` |

The four binaries are gitignored (regenerable). GitHub Release
[`pwg-tm-canonical-v1.0.1`](https://github.com/gasyoun/SanskritLexicography/releases/tag/pwg-tm-canonical-v1.0.1) carries the bytes. Tracked here:
[manifest.json](manifest.json), [coverage.json](coverage.json),
[loss_ledger.json](loss_ledger.json), [SHA256SUMS](SHA256SUMS),
[DATASHEET.md](DATASHEET.md), [CITATION.cff](CITATION.cff),
[LICENSE-DATA](LICENSE-DATA).

## Coverage denominators (do not collapse)

| Denominator | Value |
|---|---|
| Green publication records in this pack | **2,392 / 2,392** lossless |
| Indexed PWG headwords | 98,639 (94,074 unique k1) |
| Wave-1 frozen queue | 5,000 unique k1 (`f024ec4b0b2e58f7…`) |
| Wave-1 fragments accounted | 753,111 / 753,111 |
| Wave-1 promoted / quarantine | 655,332 / 97,779 |
| Wave-1 independent n=400 | fidelity 99.5% · equivalence 95.5% · serious error **2.5%** (floor fail) |

Wave-1 promoted fragments are **not** in the four-format green files. They stay
in the H2684 receipt as evidence, not as a published interchange.

## Rights (publish-safety GO)

- PWG German source: 19th-century public domain (Böhtlingk–Roth).
- Russian renderings: this project's own machine translation of that PD source.
- No confirmed prohibition, restricted designation, privacy exposure, or
  secrets. Rights uncertainty is recorded, not a stop.
- Data licence: CC BY 4.0. See [LICENSE-DATA](LICENSE-DATA).

DOI:
**concept** [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)
(cite this) · **version 1.0.1**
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

24-12-2026 (Opus 5.6 `claude-opus-5-6`), v1.0.1: 2,392 TMX units; 948 TEI entries /
2,392 senses; **0** unaccounted scholarly fields (153,088 checks); 0 placeholders.

14-08-2026 (Grok 4.6 `grok-4.6`), v1.0.0: 2,392 TMX units; 953 TEI entries / 2,392
senses; SHACL pass; **0** unaccounted scholarly fields (153,088 checks).

_Dr. Mārcis Gasūns_
