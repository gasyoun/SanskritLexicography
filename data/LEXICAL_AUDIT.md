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

## Exchange profile

Run the [exporter](lexical_exchange.py) with Python 3.10+ at repository root.
Use a new directory for each export. The last command is the release check and
uses [Jing](https://github.com/relaxng/jing-trang) on PATH or an explicit
[Jing JAR](https://github.com/TEIC/TEI/blob/dev/P5/Utilities/lib/jing.jar)
and the official [TEI Lex-0 0.9.5 schema](https://github.com/BCDH/tei-lex-0/blob/gh-pages/releases/v0.9.5/schema/lex-0.rng).
Save the raw RNG without changing its bytes.

```sh
python3 data/lexical_exchange.py /tmp/ws-sample
python3 data/lexical_exchange.py --pool /tmp/ws-pool
python3 data/lexical_exchange.py --rng /tmp/lex-0.rng --jing /tmp/jing.jar /tmp/ws-validated
python3 data/lexical_exchange.py --pool --rng /tmp/lex-0.rng --jing /tmp/jing.jar /tmp/ws-pool-validated
```

| Output | Meaning | Boundary |
|---|---|---|
| index.xml | [TEI Lex-0 entry](https://lex-0.org/entries.html) with explicit language, XML ID and lemma form containing the lookup key | A source index. No restoration of the printed spelling, inflectional analysis or sense numbering. |
| index.nt | [OntoLex-Lemon](https://www.w3.org/2016/05/ontolex/) LexicalEntry → lexicalForm → Form → writtenRep in N-Triples | One resource per source row, even with identical keys. No cross-dictionary equality claims. |
| dataset.jsonld | Schema.org Dataset, input URL, version, language, formats and SHA-256 per distribution | Local metadata. No new DOI, license or public distribution implied. |

IDs combine dictionary code and literal L identifier, preserving decimals.
The private-use language tag `sa-Latn-x-slp1` identifies the project convention.
UUIDv5 names use the URL namespace and the pinned TSV URL plus a hash sign and
the XML ID, with a further `-form` suffix for forms. These are snapshot-specific
identifiers. Match back through the input and identifier, never by spelling alone.

The [FAIR principles](https://www.go-fair.org/fair-principles/) guide the metadata.
For reuse, cite the source snapshot and export revision. Confirm rights by edition
before redistribution. Publish the validated package and metadata together in a
persistent repository when cleared. This profile does not certify FAIR compliance.
The [tests](test_typology_exchange.py) check record correspondence and hashes.
Jing accepted both XML documents on 20 December 2026. Removing the required
entry type failed validation. The exporter verifies the schema digest before
invoking Jing and stops before writing on failure. These checks concern the
generated form indexes only. Serd independently parsed both N-Triples files.

| Validation input | SHA-256 |
|---|---|
| TEI Lex-0 0.9.5 RNG | `35e73fef48526634714bdf3d16b924f958fca078a903d0bdc2dd4d7d116d1aaa` |
| Jing JAR | `ce1d326e483b1c0d4f58f957b596e79928b8913c42e167c4bfe43328329e74c6` |
| 79-entry XML | `d8714edbe640184d7285affac6ae888d8d18d447bdc4c079d343df442da9779e` |
| 2,100-entry XML | `78f2726b92b58a670e0daac48130afc90ae2ae7318b25ea6d7658f690970ea51` |
Validate both exports against a recorded schema version and digest before claiming
schema conformance. The optional validation stops before writing on failure.

## Reproduction checks

Run `python3 tests/test_lexical_reproducibility.py` from the repository root.
The [offline test entry point](../tests/test_lexical_reproducibility.py) is
collected by the existing [suite](../tests/run_offline_suite.py) in
[CI](../.github/workflows/ci.yml). The standalone command uses the standard library.

| Observation | What the check establishes |
|---|---|
| 44 dictionaries, 1,496,157 records | Each row totals correctly. All 176 class shares agree with the integer counts at the precision of the table and the [report](DEFINITION_TYPOLOGY_WS2_4_2026.md). |
| 79 sample and 2,100 pool records | No shared dictionary plus L identifiers in these two exports. Different editions can still share text or lexemes. |
| 30 pinned files | Recomputes raw-byte digests, checks the archived line counts and compares the 26 distinct counts to the historical report. |
| 79 and 2,100 exported forms | Checks deterministic generation and exact agreement between source keys, XML and RDF literals. |

The published report originally gave VEI residual as 5.1%. The table gives
192/3,834, which rounds to 5.0%. It also attributed a high list-class share
to ABCH (460/1,965, 23.4%). ACPH has 55/163 (33.7%). The ranking now follows
the counts before rounding. The residual category includes multiple kinds of
material and cannot be interpreted as an error rate.

The census check reconciles archived aggregates. To repeat classification
from dictionary bodies, use a separate output directory as in the [method](DEFINITION_TYPOLOGY_WS2_4_2026.md#method).
Record the exact csl-orig commit, file digests, classifier revision and interpreter
version. Compare counts per dictionary before interpreting any change in shares.
Unverified source versions, missing reviewer decisions and schema validation
remain separate research tasks. A successful offline check cannot settle them.
