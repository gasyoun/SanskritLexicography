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

## Independent review

The [decision record](../docs/adr/2026-12-20-definition-axes.md) explains why
the [two-axis tool](typology_axes.py) leaves the original labels intact.

```sh
python3 data/typology_axes.py --project > /tmp/legacy.tsv
python3 data/typology_axes.py --blind > /tmp/blank.tsv
python3 data/typology_axes.py --compare /tmp/a.tsv /tmp/b.tsv
```

The first command projects 79 legacy labels to structural hints only.
The second gives 2,100 keys with no predictions or class ordering. Supply
separate copies to two readers with the [source sheets](DEFINITION_TYPOLOGY_POOL_300x7_2026.md).
They must work independently before either sees predictions or the other reading.
Keep originals private. Each reader supplies a stable reviewer ID, one value per
axis and evidence (edition and page or entry locator plus a brief rationale).
Preserve textual IDs including decimal suffixes, tabs as separators and UTF-8.
Use no tabs or line breaks inside fields.

| Axis | Values and decision rule |
|---|---|
| form | `unit` one compact gloss, `list` coordinated glosses, `extended` prose or enumerated blocks, `residual` no substantive gloss, `mixed` distinct structures, `uncertain` insufficient context |
| relation | `translation` cross-language equivalent, `synonymy` same-language equivalence asserted by the source, `description` explanatory account, `cross_reference` pointer, `multiple_senses` explicit sense distinctions, `mixed` distinct relations, `uncertain` insufficient evidence, `inapplicable` no semantic content |

Read the whole record. Exclude punctuation in citations from list counts.
For MW 132540 the excerpt suggests list and translation. For MW 244096 the
comma before L. introduces a citation. Neither example supplies a human decision.
Where different blocks disagree, use mixed and identify the blocks in evidence.

The last command needs completed sheets. It reports raw agreement and unweighted
Cohen’s κ per axis across paired records, counting uncertainty as a category.
Identical constant marginals give undefined κ (JSON null). Results describe this
stratified sample. Distinct IDs alone cannot establish reader independence.
A third reader should resolve the returned keys against the source and retain both
original readings alongside the rationale. No expert agreement is claimed here.
