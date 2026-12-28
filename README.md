# SanskritLexicography

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21306715.svg)](https://doi.org/10.5281/zenodo.21306715)

_Created: 14-06-2026 · Last updated: 24-12-2026_

A **data and research workspace** for Sanskrit digital lexicography — not a
software project. Its focus is Cologne Digital Sanskrit Lexicon headword lists,
cross-dictionary comparison, AI-assisted Russian translations of the dictionaries,
and teaching material for Sanskrit lexical and syntactic study.

The repository is part of the wider
[Sanskrit Lexicon](https://github.com/sanskrit-lexicon) ecosystem. It collects
large reference files, headword exports, research notes, translation pipelines,
and lecture material that support work on dictionary structure, corpus alignment,
and learner-facing lexicographic tools. Some Python tooling now lives under
[RussianTranslation/src/](https://github.com/gasyoun/SanskritLexicography/tree/master/RussianTranslation/src),
so the repo is hybrid in practice — but the content, not the code, is the point.

For a capability inventory (what dictionaries, interfaces, datasets, and tools
actually exist across the ecosystem, each with a stable ID and a real example),
see [FEATURES_INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FEATURES_INDEX.md).

## Contents

| Path | Purpose |
|---|---|
| [HeadwordLists/](https://github.com/gasyoun/SanskritLexicography/tree/master/HeadwordLists) | Exported and derived headword lists for CDSL dictionaries (MW, PWG, PWK, AP, BHS, CAE, CCS, SCH, SKD, VCP, VEI, and more), aggregate comparison files, and the external [Catalan-Pujol/](https://github.com/gasyoun/SanskritLexicography/tree/master/HeadwordLists/Catalan-Pujol) Sanskrit–Catalan wordlist + CDSL-coverage analysis. |
| [RussianTranslation/](https://github.com/gasyoun/SanskritLexicography/tree/master/RussianTranslation) | Two independent AI translation pipelines: `mw_ru` (Monier-Williams → Russian) and `pwg_ru` (PWG/Böhtlingk-Roth → Russian/English), plus their prompts, audits, and reference-shelf harvests. See the pipeline pointers below. |
| [Syntax-Lectures/](https://github.com/gasyoun/SanskritLexicography/tree/master/Syntax-Lectures) | Markdown and HTML lecture material (mostly Russian) on Sanskrit particles and syntax, including the interactive [particle explorer](https://github.com/gasyoun/SanskritLexicography/blob/master/Syntax-Lectures/sanskrit_particles_explorer.html). |
| [literature/md/](https://github.com/gasyoun/SanskritLexicography/tree/master/literature/md) | Full-text markdown extractions of the research literature collection, plus a set of paraphrase digests (citation + scope summary, no reproduced text) — for the nine Russian/Soviet works the digest and the full text sit side by side; elsewhere a digest may stand alone in place of a work not redistributed here. See [literature/md/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/literature/md/README.md) for which is which. See [literature/md/INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/literature/md/INDEX.md) for the cross-repo relevance map (sources tagged by which dictionary repo, corpus pipeline, or paper they serve). Source PDFs/EPUBs/DOCs are not versioned in this repo. |
| [papers/](https://github.com/gasyoun/SanskritLexicography/tree/master/papers) | Holds only the paper-priv sweep positive control ([CANARY_paper_priv.md](https://github.com/gasyoun/SanskritLexicography/blob/master/papers/CANARY_paper_priv.md)) — manuscript-shape files were removed to private repos (STANDING_POLICY_PAPER_WORK_PRIVATE_REPOS_ONLY, PR #2385); the paper pipeline is documented in [PUBLICATION_PIPELINE_DEEP_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/PUBLICATION_PIPELINE_DEEP_MANUAL.md). |
| [data/](https://github.com/gasyoun/SanskritLexicography/tree/master/data) | Derived cross-dictionary datasets (headword-overlap matrix, csl-orig markup-tag census, **definition typology** — synonym/equivalent/encyclopedic over all 44 csl-orig dicts) with the generator scripts that produced them, plus the byte-exact **dhātu-pāṭha XML corpus layer** [data/dhp/](https://github.com/gasyoun/SanskritLexicography/tree/master/data/dhp) (Westergaard + Scharf Mādhavīya, H4538). See [DEFINITION_TYPOLOGY_WS2_4_2026.md](https://github.com/gasyoun/SanskritLexicography/blob/master/data/DEFINITION_TYPOLOGY_WS2_4_2026.md) and [data/dhp/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/data/dhp/README.md). |
| [docs_site/](https://github.com/gasyoun/SanskritLexicography/tree/master/docs_site) | Static research-site builder (`build_site.py`, zettelkastenwiki) over [docs_site/wiki/research/](https://github.com/gasyoun/SanskritLexicography/tree/master/docs_site/wiki/research), plus its pytest suite. Built and tested; not deployed. |
| [Digital_Sanskrit_Lexicography-BOOK/](https://github.com/gasyoun/SanskritLexicography/tree/master/Digital_Sanskrit_Lexicography-BOOK) | Draft of the English article-based monograph (book plan, Brill proposal, rights table, early chapters). |
| [ReverseDictionary/](https://github.com/gasyoun/SanskritLexicography/tree/master/ReverseDictionary) | Working materials for an unpublished reverse dictionary of Sanskrit (sorted by word ending; ~266,820 headwords). |
| [IndischeSprueche/](https://github.com/gasyoun/SanskritLexicography/tree/master/IndischeSprueche) | Böhtlingk *Indische Sprüche* subhāṣita dataset (7,537 JSONL records) with pointers to the canonical editions elsewhere. |
| [article-comparison/](https://github.com/gasyoun/SanskritLexicography/tree/master/article-comparison) | Single-headword comparison of dictionary articles across the CDSL corpus (verbatim, gloss-review, per-sense, and table views per word). |
| [epistemic_dashboard/](https://github.com/gasyoun/SanskritLexicography/tree/master/epistemic_dashboard) | Generated HTML dashboard over the seven epistemic sibling registries (ASSUMPTIONS … GLOSSARY). Regenerated, not hand-edited. |
| [findings_dashboard/](https://github.com/gasyoun/SanskritLexicography/tree/master/findings_dashboard) | Generated HTML dashboard over [FINDINGS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) (importance/staleness breakdowns, platform-liveness board), refreshed monthly. |
| [progress_dashboard/](https://github.com/gasyoun/SanskritLexicography/tree/master/progress_dashboard) | Public **web kitchen** for PWG→RU ([live `/progress/`](https://gasyoun.github.io/SanskritLexicography/progress/)) — progress + speed/cost/idle/calendar/changelog; browser poll **60 s**. Twin: local ops at `127.0.0.1:8765` (**5 s**, not published). See [progress_dashboard/README](https://github.com/gasyoun/SanskritLexicography/blob/master/progress_dashboard/README.md) · [RU deep manual §2d](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/RUSSIANTRANSLATION_DEEP_MANUAL.md). |
| [ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md) | Research roadmap covering csl-atlas review, publication plans, FAIR gaps, standards exports, and learner-layer work. |
| [REFERENCES.md](https://github.com/gasyoun/SanskritLexicography/blob/master/REFERENCES.md) | Provenance (source, date, producer, size) for the large reference assets — `CDSL-2025.pdf`, `DCS_statistical_evaluation.htm`, `DCS-Moniers-roots-w-references.html`, `helpmorphids.html`, `gasuns_cologne-zograf_2019.pdf`, and others. |

## Documentation map

Where to read what.

**Orientation**

- [README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/README.md) — this file: overview and entry points.
- [ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md) — research direction, publication plan, FAIR/standards gaps.
- [FEATURES_INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FEATURES_INDEX.md) — capability inventory (what exists across the ecosystem, with stable IDs).
- [CHANGELOG.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CHANGELOG.md) — what changed, by dated snapshot.

**Manuals (by audience)** — deep, standalone guides in
[docs/manuals/](https://github.com/gasyoun/SanskritLexicography/tree/master/docs/manuals)
([router](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/README.md)):

- [MAINTAINER_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/MAINTAINER_MANUAL.md)
  — operating/extending the repo (conventions, the pipelines, the epistemic
  registries). English.
- [RESEARCHER_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/RESEARCHER_MANUAL.md)
  — the evidence-graded thesis, paper pipeline, what's citable. English.
- [STUDENT_MANUAL_RU.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/STUDENT_MANUAL_RU.md)
  — teaching material and what's usable today. Русский.
- [DATA_REUSE_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/DATA_REUSE_MANUAL.md)
  — dataset formats, encodings, traps, rights. English.
- [RUSSIANTRANSLATION_DEEP_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/RUSSIANTRANSLATION_DEEP_MANUAL.md)
  — subsystem deep manual for the two translation pipelines (`mw_ru`, `pwg_ru`). English.
- [HEADWORDLISTS_DEEP_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/HEADWORDLISTS_DEEP_MANUAL.md)
  — subsystem deep manual for the headword exports, union, and comparison tooling. English.
- [PUBLICATION_PIPELINE_DEEP_MANUAL.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/manuals/PUBLICATION_PIPELINE_DEEP_MANUAL.md)
  — subsystem deep manual for the paper pipeline (A-IDs, readiness, venues). English.

Two thin root sheets index the manual set without duplicating it:
[MANUAL_LEXICON_WORKSPACE_AGENTS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/MANUAL_LEXICON_WORKSPACE_AGENTS.md)
(for agents, English) and
[MANUAL_LEXICON_WORKSPACE_HUMAN_RU.md](https://github.com/gasyoun/SanskritLexicography/blob/master/MANUAL_LEXICON_WORKSPACE_HUMAN_RU.md)
(for humans, Русский).

**Contributors & agents**

- [CONTRIBUTING.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRIBUTING.md) — how to contribute.
- [CLAUDE.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CLAUDE.md) — repo conventions for Claude Code (key1/key2, BOM caveat, external-refs-as-plain-text); defers ecosystem/taxonomy to the org-level CLAUDE.md one directory up.
- [HANDOFF.md](https://github.com/gasyoun/SanskritLexicography/blob/master/HANDOFF.md) — retired pre-H### orientation note, kept as a pointer to the current manuals and the session journal.
- [CODE_OF_CONDUCT.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CODE_OF_CONDUCT.md) — community expectations.

**Epistemic registries** — the acts a FINDINGS log can't hold (relying,
disagreeing, not-yet-knowing, abandoning, reproducing, decaying, defining):
[FINDINGS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) ·
[ASSUMPTIONS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ASSUMPTIONS.md) ·
[CONTRADICTIONS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) ·
[GAPS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) ·
[DEAD_ENDS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/DEAD_ENDS.md) ·
[RECIPES.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RECIPES.md) ·
[STALENESS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/STALENESS.md) ·
[GLOSSARY.md](https://github.com/gasyoun/SanskritLexicography/blob/master/GLOSSARY.md).

**Material, by area**

- [HeadwordLists/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/README.md) — headword exports: naming, key1/key2, encoding, the dictionary-code table.
- [HeadwordLists/works_catalogue/NCC_MSS_UNIT_SEMANTICS_2026-10-19.md](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/works_catalogue/NCC_MSS_UNIT_SEMANTICS_2026-10-19.md) — what an NCC manuscript witness unit is: the printed-reference unit vs the VisualDCS workbook's `mss` cell, the 20-work canary measured both ways, and the [v2 proposal](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/works_catalogue/NCC_MSS_UNIT_SEMANTICS_PROPOSAL_V2_2026-10-19.md) (the workbook is comparison only, never a census).
- [Syntax-Lectures/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/Syntax-Lectures/README.md) — particle lectures, Zaliznyak schema, interactive explorer, Apte entries.
- [RussianTranslation/mw_ru.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/mw_ru.md) — how the AI Russian Monier-Williams translation was made (+ the stage prompts in [RussianTranslation/mw_ru_prompts/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/mw_ru_prompts/README.md)).
- [RussianTranslation/PIPELINE_HISTORY.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/PIPELINE_HISTORY.md) — chronological orientation for the `pwg_ru` PWG→RU/EN pipeline (major fixes, recurring failure patterns, current state); read before touching pwg_ru code.
- [RussianTranslation/NWS_AUDIT_REPORT.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/NWS_AUDIT_REPORT.md) — living cumulative report of the NWS attribution-parser audit (per-section roll-up, real-loss taxonomy, source errata).
- [PWG_LAYER_COMBINATIONS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/PWG_LAYER_COMBINATIONS.md) — how a PWG entry is assembled from up to 5 dictionary layers (PWG/PW/SCH/PWKVN/NWS), the fixed merge order in `dict_merge.py`, and a measured co-occurrence tally showing no-PWG combinations (esp. PW-only) are common, not edge cases.
- [RussianTranslation/LITERATURE_FOR_PWG_RU.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/LITERATURE_FOR_PWG_RU.md) — the reference-shelf harvest for the Sanskrit→Russian PWG translation, mined by pipeline insertion point; with the per-manual audit [RussianTranslation/MANUALS_FOR_PWG_RU.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/MANUALS_FOR_PWG_RU.md) and the five-manual theory deep-dive [RussianTranslation/MANUALS_FIVE_DEEP_DIVE.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/MANUALS_FIVE_DEEP_DIVE.md).
- [RussianTranslation/src/pwg_four_tier_store_impact.py](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/pwg_four_tier_store_impact.py) — the measured store impact of PWG's **four** enumeration tiers (H3948): how many existing `pwg_ru` rows corrected segmentation *would* change, reported as a range (12 precise · 990 unaffected · 2,210 unresolvable out of the 3,212 affected rows of 11,462) rather than a single number; the tier rules themselves live in [RussianTranslation/src/microstructure.py](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/microstructure.py) and the verdict in [FINDINGS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) §453. **Nothing was rewritten** — the re-translation call is a human decision.
- [RussianTranslation/data/cyrillic_proper_noun_slp1.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/data/cyrillic_proper_noun_slp1.tsv) — the validated **Cyrillic→SLP1 proper-noun table** (622 rows — the 534-row H3985 build plus the H4750 +88-row inm/pui backfill) keyed only from IAST witnesses printed beside the Cyrillic name, never from reverse-transliteration rules (GAPS §6 half-closed, [FINDINGS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md) §629); built by [RussianTranslation/tools/h3985_cyr_slp1_table.py](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/tools/h3985_cyr_slp1_table.py) with the tier/coverage report [RussianTranslation/reports/H3985_cyr_slp1_validation.json](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/reports/H3985_cyr_slp1_validation.json). The 20 fully-Cyrillic name indices with no IAST witness are left **unkeyed on purpose**.
- [REFERENCES.md](https://github.com/gasyoun/SanskritLexicography/blob/master/REFERENCES.md) — provenance for the large reference assets.
- [literature/md/INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/literature/md/INDEX.md) — cross-repo relevance map for the research literature collection.

## Headword lists

The files in [HeadwordLists/](https://github.com/gasyoun/SanskritLexicography/tree/master/HeadwordLists)
are named to show both the dictionary/source and the kind of key exported. For
example, in the frozen 2014-era snapshot
[HeadwordLists/then-2014/](https://github.com/gasyoun/SanskritLexicography/tree/master/HeadwordLists/then-2014):
[MW-unique-key1-193978.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/MW-unique-key1-193978.txt),
[MW-unique-key2-198220.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/MW-unique-key2-198220.txt),
[PWK-unique-key2-133741.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/PWK-unique-key2-133741.txt),
[SCH-accents-IAST-20247.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/SCH-accents-IAST-20247.txt),
[mw-apte-mcdonell-hk.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/mw-apte-mcdonell-hk.txt).
The trailing number usually records the entry count in that export. Current
exports live in
[HeadwordLists/now-2026/](https://github.com/gasyoun/SanskritLexicography/tree/master/HeadwordLists/now-2026)
with slightly different counts (e.g.
[MW-unique-key1-194084.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/now-2026/MW-unique-key1-194084.txt)).

### key1 and key2

- `key1` is a normalized computational key. It may not exist as a form printed
  in the source dictionary, but it is useful for machine comparison — matching,
  deduplication, joining.
- `key2` is closer to the original printed form (retains `-`, `--`, `/` accent
  marks) and is generally the better key for display, citation, and
  philological inspection — editorial review, citation, checking the digitized
  text against the printed source.

The full naming/encoding conventions (including the BOM caveat — some exports
carry a UTF-8 BOM and some do not) live in
[HeadwordLists/README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/README.md).

## Russian translation pipelines

[RussianTranslation/](https://github.com/gasyoun/SanskritLexicography/tree/master/RussianTranslation)
holds two independent, high-traffic AI translation efforts:

- **`mw_ru`** — a multi-pass, multi-model AI Russian translation of
  Monier-Williams (translate → two independent QA judges → re-translate of
  rejects). Only English "wrapper" prose is translated; Sanskrit, grammar
  abbreviations, and source references are deliberately left untouched. See
  [RussianTranslation/mw_ru.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/mw_ru.md).
- **`pwg_ru`** — a separate PWG (Böhtlingk-Roth) → Russian (primary) and English
  (secondary) pipeline, run headword-by-headword at scale. Start at
  [RussianTranslation/PIPELINE_HISTORY.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/PIPELINE_HISTORY.md)
  for orientation before touching any pwg_ru code.

## Research directions

The current roadmap frames the work around evidence-graded digital lexicography:

- dictionary evidence should be reproducible and citable;
- inferred, derived, observed, and reviewed claims should be kept distinct;
- Sanskrit's European and indigenous lexicographic traditions should be modeled
  as parallel evidence systems rather than flattened into one format;
- learner-facing tools should connect dictionary evidence with corpus frequency
  and grammatical information.

See [ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md)
for the publication plan, FAIR/standards gaps, and proposed learner-layer work.

## Working with the data

Most files are plain text and can be inspected with standard command-line tools
or loaded into scripts. A few files are large enough to be awkward in an editor
— especially `sanhw1.xlsx`, `DCS_statistical_evaluation.htm`, and the PWG/PWK
error-list exports — so use streaming/CLI tools on those. All files are UTF-8;
BOM state is inconsistent across exports, so check before transforming and
preserve the existing state on write.

**Python floor: ≥ 3.10.** The repo's Python tooling (generators under
[data/](https://github.com/gasyoun/SanskritLexicography/tree/master/data), the
pipelines under
[RussianTranslation/src/](https://github.com/gasyoun/SanskritLexicography/tree/master/RussianTranslation/src))
uses `Path.write_text(newline=)`, which requires Python 3.10+. The repo is
deliberately not a package, so the floor is declared here rather than in a
`pyproject.toml` `requires-python` (cf. kosha's `requires-python = ">=3.12"`).

Suggested entry points:

1. `HeadwordLists/now-2026/*unique-key1*.txt` for normalized matching tasks.
2. `HeadwordLists/now-2026/*unique-key2*.txt` for print-form and display tasks.
3. [HeadwordLists/then-2014/mw-apte-mcdonell-hk.txt](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/then-2014/mw-apte-mcdonell-hk.txt) for a ready-made comparison across major Sanskrit dictionary traditions.
4. [Syntax-Lectures/sanskrit_particles_lectures.md](https://github.com/gasyoun/SanskritLexicography/blob/master/Syntax-Lectures/sanskrit_particles_lectures.md) as the main teaching note for the particles material, and [Syntax-Lectures/sanskrit_particles_explorer.html](https://github.com/gasyoun/SanskritLexicography/blob/master/Syntax-Lectures/sanskrit_particles_explorer.html) in a browser for the interactive, student-facing version.
5. [ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ROADMAP_ATLAS_FAIR_PUBLICATIONS_2026_2027.md) to understand how this repository connects with csl-atlas, VisualDCS, csl-standards, and publication work.

## Contributing

Contributions should follow
[CONTRIBUTING.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRIBUTING.md).
In short: fork, create a feature branch, submit a pull request referencing any
related issue. For larger data changes, include the source of the data, the
transformation method, and enough counts or checksums for another maintainer to
reproduce the result.

## Citation

Archived on Zenodo; every published GitHub release is deposited automatically and
gets its own version DOI.

**Cite the concept DOI — [10.5281/zenodo.21306715](https://doi.org/10.5281/zenodo.21306715)** —
unless you need to pin an exact snapshot. It is version-independent and always
resolves to the newest release, so a citation written against it does not rot.
To cite the precise state you used instead, take the **version** DOI from that
release's own notes.

Full metadata (author, ORCID, licence, version) is in
[CITATION.cff](https://github.com/gasyoun/SanskritLexicography/blob/master/CITATION.cff),
which carries the concept DOI for the same reason.

A **derived dataset** released from this repository carries its own DOI, separate
from the repository's — see
[data/FAIR_RELEASE_1.md](https://github.com/gasyoun/SanskritLexicography/blob/master/data/FAIR_RELEASE_1.md)
and the [PWG translation-memory pack](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm/README.md)
(2,544 machine-translated German–Russian records, CC BY-NC-SA 3.0, [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)).

## License

Distributed under the MIT License. See
[LICENSE](https://github.com/gasyoun/SanskritLexicography/blob/master/LICENSE).

Datasets carry their own licences, stated in each dataset's README. Text taken from the Cologne
dictionaries follows the licence in that dictionary's header file, often CC BY-NC-SA 3.0.

_Dr. Mārcis Gasūns_
