_Created: 01-08-2026 · Last updated: 24-12-2026_

# pwg_ru data & edition licence

`SPDX-License-Identifier: CC-BY-NC-SA-3.0`

The **pwg_ru dataset and edition** — the assembled cards, the Russian translations
produced by this pipeline, the stratification and `<ls>`→stratum maps, and the
documentation in this directory — are licensed under the **Creative Commons
Attribution-NonCommercial-ShareAlike 3.0** licence (CC BY-NC-SA 3.0). These files
carry the German text of the Cologne digital edition, so they follow the licence in
Cologne's header files. Until 24-12-2026 this file said CC BY-SA 4.0. Evidence:
[FINDINGS §659](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS.md).

- Full text: <https://creativecommons.org/licenses/by-nc-sa/3.0/legalcode>
- Summary: <https://creativecommons.org/licenses/by-nc-sa/3.0/>

You may share and adapt this material for non-commercial purposes, provided you
(a) give appropriate credit to the pwg_ru project, the Cologne Digital Sanskrit
Dictionaries and the underlying **Petersburg Dictionary** (PWG, Böhtlingk–Roth), and (b) license your contributions under the
same terms.

## Scope and third-party rights (important)

This licence covers **only the pwg_ru project's own work**. It does **not**
relicense third-party material:

- **The source dictionary PWG** (Böhtlingk–Roth) is in the public domain as a
  printed book; we credit it, we do not own it. The German text used here is that of
  the Cologne digital edition, whose [header files](https://github.com/sanskrit-lexicon/csl-orig/tree/master/v02) state their own terms:
  CC BY-NC-SA 3.0 for PWG, PW and SCH, and CC BY 4.0 for PWKVN (read 24-12-2026).
- **Modern Sanskrit–Russian reference dictionaries** (Kochergina, Smirnov,
  Frisch) remain third-party works, but the project has copyright approvals for
  extensive use in the publishable `pwg_ru` edition. They are therefore **not**
  limited to evidence-only use, and their approved text may appear in card body
  material with source attribution/provenance. See
  [RIGHTS_APPROVALS.md](RIGHTS_APPROVALS.md).
- **Public-domain sources** — **Knauer** (d. 1917) and **Kossowich** (d. 1883)
  — may be quoted verbatim, with attribution, as before.
- **Modern corpus translations** remain tied to their source corpus/project
  permissions. Keep citation/provenance metadata on every reused passage.
- **Elizarenkova's Russian Rig-Veda translation** (accessed via
  [`src/vedaweb_ru_witness.py`](src/vedaweb_ru_witness.py), sourced from VedaWeb 2.0,
  Universität zu Köln) is **CC BY 4.0**, confirmed explicitly for that specific hosted
  resource (see [`CORPUS_PROVENANCE.md`](CORPUS_PROVENANCE.md#rv-citation-witness-vedaweb-cc-by-40-distinct-from-the-corpus-above)).
  This is a separate copy/rights posture from the Elizarenkova text inside the
  `SamudraManthanam` corpus (grey-rights, not redistributed here or anywhere public).

## Released TM pack

The four-format translation-memory pack released as
[`release/pwg_tm/`](https://github.com/gasyoun/SanskritLexicography/tree/master/RussianTranslation/release/pwg_tm)
(GitHub release [`pwg-tm-canonical-v1.0.2`](https://github.com/gasyoun/SanskritLexicography/releases/tag/pwg-tm-canonical-v1.0.2),
Zenodo DOI [10.5281/zenodo.21932900](https://doi.org/10.5281/zenodo.21932900)) is
licensed **[CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)**, the same licence as this file. Its own
[LICENSE-DATA](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm/LICENSE-DATA)
and [CITATION.cff](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm/CITATION.cff)
declare it. It contains the Cologne German text, so it follows the terms in the
Cologne headers. Versions 1.0.0 and 1.0.1 were labelled CC BY 4.0 on the reasoning
that the source is public domain; that is true of the print, not of the digital text.

**Sibling files.** `release/translation_memory/`, `release/corpus_tm/public_full.*` and
`release/sa_ru_terminology/`, listed in
[PUBLISH_PACKET.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/PUBLISH_PACKET.md)
§1, are under CC BY-NC-SA 3.0 too. The 16 cards from the Halle *Nachtragswörterbuch*,
for which no licence statement is on file, were taken out of them on 24-12-2026. Their
ids, without text, are in
[withheld.v1.json](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/release/pwg_tm_canonical/withheld.v1.json).

The **code** in this repository is licensed separately; see the repository's
top-level `LICENSE`.

## How to cite

> *pwg_ru: a Russian edition of the Sanskrit–German Petersburg Dictionary (PWG,
> Böhtlingk–Roth), produced with corpus-attested sense harvesting.* Sanskrit
> Lexicon / Cologne Digital Sanskrit Dictionaries. CC BY-NC-SA 3.0.

A machine-readable [CITATION.cff](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/CITATION.cff)
sits beside this file and declares the same `CC-BY-NC-SA-3.0` licence. It stays at
`version: unreleased` until the immutable edition cut is archived and a DOI is
registered against it — see [DOI_PLAN.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/DOI_PLAN.md).

_Dr. Mārcis Gasūns_
