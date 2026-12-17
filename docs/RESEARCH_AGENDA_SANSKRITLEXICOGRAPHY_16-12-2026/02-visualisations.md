# RESEARCH AGENDA SL gen-2 · Part 02 — Visualisation proposals

_Created: 16-12-2026 · Index: [README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md)_

Repo stack today: standalone single-file HTML over committed feeds — [data/viz/](https://github.com/gasyoun/SanskritLexicography/tree/master/data/viz) (`build_viz_pages.py`, pages stop-with-error on missing feeds), the [episteme dashboard](https://gasyoun.github.io/SanskritLexicography/episteme/), [features_index.html](https://github.com/gasyoun/SanskritLexicography/blob/master/features_index.html) (generated from the Markdown, never hand-edited), [progress dashboards](https://gasyoun.github.io/SanskritLexicography/progress/). All proposals stay in that idiom; the [Jaccard heatmap](https://github.com/sanskrit-lexicon/csl-atlas/blob/main/src/tools/dictionary-overlap.md) stays out of scope per the [viz README's own non-goals](https://github.com/gasyoun/SanskritLexicography/blob/master/data/viz/README.md).

**V1 — Witness-collapse treemap** _(new; orphan-feed view over `witness_tiers.json`, no viz exists today)_. Treemap of the 323k union headwords; tiles = witness families (MW folds into Petersburg, Apte independent, PD separate); tile area = headword count, colour = P0..P4 corroboration rung. Loader: [`witness_tiers.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/witness_tiers.json) + [`union_headwords.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/union/union_headwords.tsv). **Effort M.** (DH2-H1) · Research: the collapse ladder made visible. · Learner: "how many dictionaries actually stand behind this word."

```
┌─────────────────────────── Petersburg family ───────────────────────────┐
│  ██████████████████ PW+PWK  ████████████  MW(→Petr)  ████ pwg_ru store  │
└──────────────────────────────────────────────────────────────────────────┘
┌──── Apte (independent) ────┐ ┌── PD ──┐ ┌ DCS/Dharmamitra ┐ ┌ singles ┐
```

**V2 — Correction-history timeline, 2014–2026** _(new; diachronic)_. Stacked area of the 52,498 published events by year × dict-family; overlay: corrector-concentration line (share of events by top-5 correctors) and the correction-era boundaries. Loader: `correction_events_release.csv` (csl-observatory, E32). **Effort S–M.** (DH2-H1) · Research: correction-campaign dynamics over 12 years. · Learner: "this dictionary was fixed intensively in 2019."

```
events│      ╭─era 2─╮
      │ ▂▄▆█ █▆▄▂ █▆▆█▆▂  ← stacked by family, 2014·······2026
      └────────────────────────── time ──
```

**V3 — Episteme supersession graph** _(upgrade of the [episteme dashboard](https://gasyoun.github.io/SanskritLexicography/episteme/); surfaces the orphan [`findings_supersession.json`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/findings_supersession.json))_. Force-directed graph of the retraction/supersession chains; node colour = defect class (denominator / keying / dating / pointer), edges = `supersedes`; open vs ruled [CONTRADICTIONS](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md) states overlaid. Loader: `findings_supersession.json` + registry seeds. **Effort M.** (DH2-H8) · Research: the audit instrument as an artifact. · Learner: "why did this number change."

**V4 — Work-dating scatter with invalid-sigla flags** _(new; diachronic; over the committed [E53 table](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/src/work_dating_table.json))_. X = work median date (−1200…+1800 CE), Y = citation-window count per work (E38 node table), point size = window mass; `Spr.`/`ŚKDR.` rendered as hollow "dates nothing" markers; the 11 human-ruled datings from the [vote sheet](https://gasyoun.github.io/vote/sheets/pwg_c2p2_work_dating_11.html) shown as decided/contested. **Effort S.** (DH2-H2) · Research: the dating layer as a first-class surface. · Learner: "which texts the dictionary leans on, and how old they are."

```
windows│            ● MW
       │        ● MBh
       │     ● RV      ● Kathās
       │  ● RV-med  ○Spr ○ŚKDR   ← hollow = dating-invalid
       └────────────────────────── CE ──
```

**V5 — Markup heat strip + defect overlay** _(upgrade of [data/viz/markup_tag_heatmap.html](https://github.com/gasyoun/SanskritLexicography/blob/master/data/viz/markup_tag_heatmap.html))_. The existing tag×dict heatmap gains an overlay row-set: per-dict `AB-MUTATED`/`GLOSS-DE-RESIDUE` gate-flag rates (the DH2-H7 feed), so under-marking and downstream defects land on one screen. Loader: existing [`markup_tag_census.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/data/markup_tag_census.tsv) + the new gate tallies. **Effort S.** · Research: the DH2-H7 correlation at a glance. · Learner: "which dictionaries render cleanly."

**V6 — BHS recovery candidate explorer** _(new; review-sheet idiom over [`bhs_dcs_mw_key2_crosswalk.tsv`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/bhs_dcs_mw_key2_crosswalk.tsv))_. Per-BHS-headword candidate list with rule badges (which correspondence fired), approve/reject/defer keyboard flow, decisions → `decisions.json` — a direct reuse of the ACC×NCC P2 sheet architecture ([`build_p2_sheet.py`](https://github.com/gasyoun/SanskritLexicography/blob/master/HeadwordLists/works_catalogue/build_p2_sheet.py) virtualized-scroll pattern). **Effort M.** (DH2-H4) · Research: the adjudication surface for the gold. · Learner: the recovery results become a browsing layer for Buddhist forms.

---

_[Part 02 of 6 · Index](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md) · [Part 03 — ACL crosswalk](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/03-acl-crosswalk.md)_

_Dr. Mārcis Gasūns_
