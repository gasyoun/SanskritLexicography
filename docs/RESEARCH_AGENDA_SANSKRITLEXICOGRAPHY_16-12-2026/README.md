# RESEARCH AGENDA — SanskritLexicography (generation 2, DH/ACL-anchored) · INDEX

_Created: 16-12-2026 · Last updated: 23-12-2026 (DH2-H6 measured REFUTED as specified → FINDINGS §658; DH2-H5 join blocked, 1/79 overlap — labeling @DO minted)_

**What this is.** The second-generation `/dh-memo` for [SanskritLexicography](https://github.com/gasyoun/SanskritLexicography) (repo root, not the RussianTranslation subrepo). One session = one design memo: **no pipeline runs, no data mutation, no half-built pages** — every item ends in a falsifiable spec + a future `H###` starter line. It answers the owner's five standing questions: (1) new testable hypotheses beyond the existing registers; (2) visualisations to add or upgrade; (3) reuse of non-Cologne data toward best-DH standards; (4) new sections mining committed-but-unsurfaced layers; (5) what ACL-Anthology methods teach and how they fold in. Split into parts by the repo's [token-size gate](https://github.com/gasyoun/Uprava/blob/main/DANGER_FACTS.md) (20,000 B/file); this README is the entry point and holds the shared apparatus (prior art, Phase-0 corrections, executive summary, provenance).

**Parts (all paths post-merge):**

| Part | Contents | File |
|---|---|---|
| 01 | §2 New testable hypotheses `DH2-H1..H8` | [01-hypotheses.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/01-hypotheses.md) |
| 02 | §3 Visualisation proposals V1–V6 | [02-visualisations.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/02-visualisations.md) |
| 03 | §4 ACL-Anthology method crosswalk | [03-acl-crosswalk.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/03-acl-crosswalk.md) |
| 04 | §5 New sections + §6 prioritised build backlog | [04-sections-and-backlog.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/04-sections-and-backlog.md) |
| 05 | §7 Deferred / out-of-scope + @DECIDE/@DO surfaced | [05-deferred-and-gtd.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/05-deferred-and-gtd.md) |
| 06 | **ADDENDUM 17-12-2026** — lexicography-literature anchoring (A1–A9) + estate-layer upgrades (B1–B8) + learner §F | [06-addendum-literature.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/06-addendum-literature.md) |

**Companion spec (executed 17-12-2026 under [/acl-uplift](https://github.com/gasyoun/claude-config/blob/main/commands/acl-uplift.md)):** [docs/COMPANION_DH2H3_SEMEVAL2020T1_FIT_17-12-2026.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/COMPANION_DH2H3_SEMEVAL2020T1_FIT_17-12-2026.md) — SemEval-2020 Task 1 (Latin) benchmark fit for DH2-H3: reporting transform to the shared task's terms, live-verified data sources (CC BY 4.0), pre-registered acceptance rule, homonym-keying two-way finding, honest-gap rule. Spec-only; the run rides part 04 rank 7.

## Prior art (checked first, per the /prior-art reflex — this memo deliberately does not reword either)

- [ReverseDictionary/ACL_DH_COMPATIBILITY_ANALYSIS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/ReverseDictionary/ACL_DH_COMPATIBILITY_ANALYSIS.md) (H265, 07-07-2026) — venue landscape + DH data-publication standards, **ReverseDictionary-scoped**. Its venue facts are reused (part 03) with one dated correction surfaced below.
- [RussianTranslation/ACL_TM_CROSSWALK_MEMO.md](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ACL_TM_CROSSWALK_MEMO.md) (08-07-2026) — **TM-scoped** agenda: hypotheses `TM-H1..H7`, viz `Viz-1..6`, and a 22-ID ACL crosswalk over word alignment, bitext mining, QE, consensus and data statements. This memo covers the **lexicographic layers the TM memo never touches** (witness independence, correction history, citation apparatus, the BHS gap, definition evaluation, semantic domains) and cites `TM-H*` as the nearest ID wherever the lanes meet.
- Registry side: [GAPS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md), [CONTRADICTIONS.md](https://github.com/gasyoun/SanskritLexicography/blob/master/CONTRADICTIONS.md), [FEATURES_INDEX.md](https://github.com/gasyoun/SanskritLexicography/blob/master/FEATURES_INDEX.md) (18-11-2026 state), the [episteme dashboard](https://gasyoun.github.io/SanskritLexicography/episteme/), and the [week-2 synthesis](https://github.com/gasyoun/SanskritLexicography/blob/master/SYNTHESIS_SANSKRITLEXICOGRAPHY_2026-11-13.md). No concurrent memo session on this repo found in [GTD](https://github.com/gasyoun/Uprava/blob/main/GTD_NEXT_ACTIONS.md) or `.ai_state.md` as of 16-12-2026.

## Phase-0 corrections this pass surfaced (they shape everything below)

1. **`papers/` holds only the privacy canary on the 16-12-2026 working tree.** The `.ai_state.md` claim "5 committed CSVs under [papers/](https://github.com/gasyoun/SanskritLexicography/tree/master/papers)" is **stale on this tree** — the A31 origin-census CSVs are not present (consistent with STANDING_POLICY_PAPER_WORK_PRIVATE_REPOS_ONLY, per the [synthesis §Corpus inventory](https://github.com/gasyoun/SanskritLexicography/blob/master/SYNTHESIS_SANSKRITLEXICOGRAPHY_2026-11-13.md)). No hypothesis below rests on them; the A31-dependent readouts route through the **published** [csl-observatory](https://github.com/sanskrit-lexicon/csl-observatory) event feed instead. Residual @DO mirrored to GTD.
2. **LaTeCH-CLfL 2027 closed yesterday.** H265's venue table said "CFP expected ~Nov–Dec 2026"; the verified reality: SIGHUM (LaTeCH-CLfL) 2027 at EACL 2027, Athens, 9–14 Mar 2027, submission deadline **15 Dec 2026, 23:59 AoE** ([2nd CFP](https://list.elra.info/mailman3/hyperkitty/list/corpora@list.elra.info/message/RPTJNICPXFL7NFUHMZAPBSRJD6TWCJPB), [workshop page](https://aclweb.org/portal/content/sighum-2027-workshop-former-latech-clfl)) — passed. Nearest actionable targets are now **NLP4DH 2027** (annual; 2026 deadline was 13 Mar, per H265's verified table), **ALP 2027** (watch), and the flagship **20th WSC, Dec 2027, IIT Bombay** ([2025.wsc-csdh](https://aclanthology.org/2025.wsc-csdh.0/) lineage). Venue choice stays a human call at `/paper-scaffold` time.

## 1. Executive summary — the five highest-leverage moves

1. **[P0] Two pure-join hypotheses (DH2-H5, DH2-H6) need zero acquisition** — both cross feeds already committed in `data/` and both graduate into FINDINGS rows on measurement; they are the cheapest new science this repo can buy.
2. **[P0] Witness-collapse × correction-history join (DH2-H1)** — the repo's two flagship computed assets (the E47 independence map and the published 52k-event correction feed) have never been crossed; the join is a publishable annotation-error epidemiology result and a learner-facing trust badge in one.
3. **[P1] BHS recovery ranker (DH2-H4)** — 13,604 MW-missed Buddhist headwords (74.8 %, the C20 census) get a human-adjudicated recovery path; the review-sheet adjudication machinery already exists (the ACC×NCC P2 pattern).
4. **[P1] Surface the orphan feeds as visualisations (V1, V3)** — `witness_tiers.json` and `findings_supersession.json` are committed, load-bearing, and charted nowhere; both upgrades are bounded `data/viz`-style pages.
5. **[P2] Date-stamp the venue plan** — the LaTeCH-CLfL 2027 shot is gone; NLP4DH 2027 (~Mar CFP) is the next near-term target and WSC 2027 the flagship (part 03).

---

_Provenance: analysis + authoring by GLM 5.3 Flash (`zai-coding-plan/glm-5.3-flash`), 16-12-2026. ACL IDs `2024.iscls-1.1`, `2020.emnlp-main.585`, `E17-1010`, `P16-1141`, `2020.semeval-1.1`, `2021.tacl-1.29`, `2023.emnlp-main.153` live-verified against [aclanthology.org](https://aclanthology.org) this pass (search + page fetch, 16-12-2026); reused IDs `Q18-1041`, `P18-1073`, `D18-1295` carry the TM memo's 08-07-2026 live verification. Venue facts (LaTeCH-CLfL 2027 dates) verified against the 2nd CFP + workshop pages this pass. Repo ground truth: FEATURES_INDEX.md (18-11-2026), GAPS.md (07-09-2026), the week-2 synthesis (13-11-2026), direct file reads/globs on the working tree 16-12-2026. Memo-only: build handoffs are NOT minted this session._

_Dr. Mārcis Gasūns_
