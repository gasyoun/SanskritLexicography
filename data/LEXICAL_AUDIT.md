# Lexicographic data audit

_Created: 20-12-2026 · Last updated: 20-12-2026_

## Input boundary

The [inventory](lexical_inventory.tsv) pins 30 files in the
[research snapshot](https://github.com/gasyoun/SanskritLexicography/tree/ff50ae4982012e5345c0852a7f6cbf7dd587c661).
It covers all 26 historical unique-key lists in the [comparison](../HeadwordLists/NOW_VS_THEN.md),
one flagged PWG XML file used as a witness, and the three WS2.4 tables
([sample](definition_typology_gold.tsv), [census](definition_typology_per_dict.tsv),
[review frame](definition_typology_pool_300x7_manifest.tsv)).
Its scope excludes local translation stores, scans and full dictionary bodies.

Run `python3 data/lexical_inventory.py` at repository root on a checkout preserving
Git bytes (disable automatic CRLF conversion). The [builder](lexical_inventory.py)
reads files in lexical path order within the archive, then the witness and tables.
Use `--write` only for a reviewed new baseline. Update the snapshot link and
explain every changed digest. The Git snapshot identifies these exports.
It cannot identify an undocumented upstream edition.

## Counting policy

SHA-256 and bytes include any BOM and all line endings. For row statistics,
decode UTF-8 with initial BOM handling, split lines, and skip the TSV header.
Count blank or whitespace-only rows separately. Compare all other lines literally,
including spaces, case, punctuation and accents. The second line is a spot check
for lists only. A digit or accent by itself cannot identify a scheme.

| 2014 list | Rows | Blank | Repeated nonblank occurrences beyond first | Distinct nonblank |
|---|---:|---:|---:|---:|
| AP key2 | 36,704 | 0 | 578 | 36,126 |
| MD key2 | 20,748 | 0 | 640 | 20,108 |
| PD key1 | 104,936 | 1 | 0 | 104,935 |
| All 26 | 1,723,202 | 1 | 1,218 | 1,721,983 |

The other 23 lists each have as many distinct strings as rows. Only MW key1
has a BOM among the 26. Summing per-file distinct counts counts a string again
in each file where it occurs. This total cannot be cited as a vocabulary size.
A repeated heading can have multiple analyses. No rows were removed.
