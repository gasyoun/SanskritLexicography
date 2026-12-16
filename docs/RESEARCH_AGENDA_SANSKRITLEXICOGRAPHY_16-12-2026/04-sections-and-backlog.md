# RESEARCH AGENDA SL gen-2 · Part 04 — New sections + prioritised build backlog

_Created: 16-12-2026 · Index: [README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md)_

## 5. New sections mining additional layers

Per layer: what it surfaces · reuse assets + join key · Claim → Evidence → Source chain · derivation/ETL needed + owning repo · research + learner read.

**§A — Corroboration layer beside the union.** Surfaces: per-headword independent-witness count (family-corrected) in the union/PRINT_READINESS views. Assets: [`witness_tiers.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/witness_tiers.json) × [`union_headwords.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/union/union_headwords.tsv); join key SLP1 headword. Chain: "N-dict corroboration overstates independence" (E47) → the family-corrected badge → the consumer contract [`witness_corroboration_contract.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/witness_corroboration_contract.json). ETL: one join script; **owned here**. Reads: honest provenance (research) / trust badge (learner).

**§B — Retraction/supersession layer.** Surfaces: the FINDINGS retraction graph in the episteme dashboard (V3). Assets: [`findings_supersession.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/findings_supersession.json) + the [sweep report](https://github.com/gasyoun/SanskritLexicography/blob/master/FINDINGS_SS_CITATION_SWEEP_REPORT_01-11-2026.md). Chain: "figures get superseded in patterned ways" (DH2-H8) → the rendered chain → registry tombstones as sources. ETL: renderer only; **owned here** ([epistemic_dashboard](https://github.com/gasyoun/SanskritLexicography/tree/master/epistemic_dashboard)). Reads: instrument science / "why did this number change."

**§C — Dating layer as a surface.** Surfaces: the 45-work dating table (V4) beside the citation reads. Assets: [`work_dating_table.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/work_dating_table.json) + [`C2P2_WORK_DATING_TABLE.md`](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/research/C2P2_WORK_DATING_TABLE.md); gated by `c2p2_dating_table.py --check`. ETL: none (table committed); **owned here** for the viz, VisualDCS/csl-atlas own upstream citation counts. Reads: the DH2-H2 substrate / "how old are the sources."

**§D — Zaliznyak QA-moves layer (learner-facing).** Surfaces: the committed annotation of QA moves — [`data/zaliznyak_qa_moves/`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/zaliznyak_qa_moves/README.md) (`zaliznyak_qa_moves.jsonl`, `stats.json`) — as a docs_site grammar section. Chain: "QA moves are typable" → the typed corpus → `stats.json` as source. ETL: section authoring; **owned here**. Reads: annotation-language research / student-visible "how grammarians answer questions."

**§E — Digitized dhātupāṭha layer.** Surfaces: the committed Westergaard + Mādhavīya XML ([`data/dhp/`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/dhp/README.md), SHA256-pinned) together with the Samsaadhanii×MW-roots crosswalk ([H4741 parity report](https://github.com/gasyoun/SanskritLexicography/blob/master/data/samsaadhanii_dhatupatha_mwroots_xwalk/H4741_PARITY_REPORT.md)). Chain: "dhātupāṭhas disagree in inventory" → parity counts → the crosswalk TSV as source. ETL: comparison page; **owned here**; boundary: any B7-class etymology re-derivation stays with its canonical sources (kosha/`mw_roots`), never duplicated. Reads: root-inventory variance (research) / "where does this verb root come from" (learner).

## 6. Prioritised build backlog

Ranked by leverage. Build handoffs are **not** minted this session (memo-only). Tiers: Sonnet 5 (`claude-sonnet-5`) mechanical build · Opus 4.8 (`claude-opus-4-8`) ambiguous judgment · Fable 5 (`claude-fable-5`) analysis-heavy.

| Rank | Item | Leverage | Effort | Deps | Owning repo | Tier | Starter line |
|---|---|---|---|---|---|---|---|
| 1 | DH2-H5 typology × defgen-score join + FINDINGS row | High | S | none | SanskritLexicography | Sonnet 5 | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Sonnet_SanskritLexicography_defgen-typology-join_DD.MM.YY.md and execute it.` |
| 2 | DH2-H6 semdom rank-fusion + ablation on frozen gold | High | S–M | none | SanskritLexicography | Sonnet 5 | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Sonnet_SanskritLexicography_semdom-rank-fusion_DD.MM.YY.md and execute it.` |
| 3 | DH2-H1 witness×corrections join (+ V1/V2 feeds) | High | M | join-key normalization | SanskritLexicography (statistics; csl-observatory owns the feed) | Fable 5 (design) + Sonnet 5 (build) | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Fable_SanskritLexicography_witness-corrections-join_DD.MM.YY.md and execute it.` |
| 4 | V3 supersession-graph upgrade of the episteme dashboard | Med–High | M | none | SanskritLexicography | Sonnet 5 | bundle with rank 5 |
| 5 | DH2-H8 graph census + class-concentration table | Med | S | V3 renderer | SanskritLexicography | Sonnet 5 | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Sonnet_SanskritLexicography_supersession-census_DD.MM.YY.md and execute it.` |
| 6 | DH2-H4 BHS recovery ranker + V6 adjudication sheet | High-upside | L | gold n=300 vote (human-gated) | SanskritLexicography (HeadwordLists) | Opus 4.8 (rule design) + Sonnet 5 (build) | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Opus_SanskritLexicography_bhs-recovery-ranker_DD.MM.YY.md and execute it.` |
| 7 | DH2-H3 collocation drift decomposition | Med | M | VisualDCS statistics pass | VisualDCS (compute) / here (consumption) | Fable 5 | routes via a VisualDCS handoff per [GAPS §8](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) ownership |
| 8 | DH2-H2 anthology-citation quality sample | Med | M | concordance access | SanskritLexicography | Opus 4.8 | `Read C:\Users\COMPUTER\Documents\GitHub\Uprava\handoffs\H###-Opus_SanskritLexicography_anthology-citation-quality_DD.MM.YY.md and execute it.` |
| 9 | DH2-H7 under-marking × defect join + V5 overlay | Low–Med | S | gate-log tallies ETL | SanskritLexicography | Sonnet 5 | bundle with ranks 1–2 batch |
| 10 | Venue refresh + paper scaffold off this agenda | strategic | M | human venue ruling | Uprava ARTICLES lane | Fable 5 | `/paper-scaffold` after the part-05 venue ruling |

---

_[Part 04 of 5 · Index](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md) · [Part 05 — Deferred + GTD](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/05-deferred-and-gtd.md)_

_Dr. Mārcis Gasūns_
