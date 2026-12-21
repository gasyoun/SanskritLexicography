# FINDINGS_UPRAVA_RELOCATED — Sanskrit findings relocated from Uprava

_Created: 21-12-2026 · Last updated: 21-12-2026_
_Dr. Mārcis Gasūns_

The Uprava FINDINGS register's Sanskrit-domain findings, relocated by ownership
(H8874 grill Q3/Q11, W3 move-all 21-12-2026). § IDs are the UPRAVA register's and
travel unchanged (Q7) — they do NOT join this repo's own FINDINGS.md numbering.
Bodies verbatim from Uprava FINDINGS.md at the relocation commit.

Back-pointers: [Uprava FINDINGS.md](https://github.com/gasyoun/Uprava/blob/main/FINDINGS.md) stubs · [FINDINGS_INDEX.md](https://github.com/gasyoun/Uprava/blob/main/FINDINGS_INDEX.md).

## §602 — Tamilex (Hamburg) as documentation-discipline prior art: the only structural gap it exposes in our lanes is method-as-published — a written decision procedure per lane, not per policy (29-08-2026, research pass for MG, OxAlpha)


Full comparison: [docs/LESSONS_TAMILEX_RESEARCH_DOCUMENTATION_2026.md](https://github.com/gasyoun/Uprava/blob/main/docs/LESSONS_TAMILEX_RESEARCH_DOCUMENTATION_2026.md). Tamilex ([tamilex.uni-hamburg.de](https://www.tamilex.uni-hamburg.de/)) authors a NEW historical dictionary from primary sources; our lanes (Cologne digitization, kosha aggregation, PWG→RU translation) sit at the delivery end of the same pipeline. Of seven documentation practices observed, three we already satisfy (evidence chain per claim, legacy-dictionary cross-reference, honest residue with visible denominators) — the comparison independently validates our crosswalk/claims discipline. The four gaps, ranked:

1. **The one structural gap — the decision procedure is a publishable artifact.** Their [Critical editions](https://www.tamilex.uni-hamburg.de/about/criticalediting.html) page states variant classes, precedence rules per class, and the rule that there is no justification for silently choosing a preference — argue it in notes. Our equivalent rules exist (dual-run-salvage never-silent-pick, crosswalk `_basis`, claims verdicts) but are scattered across skills, FINDINGS and RECIPES; no single page states the markup-correctness procedure for a Cologne dictionary or the crosswalk-acceptance procedure for kosha. Fix minted: per-lane editorial-method page template (OxAlpha).
2. **Per-unit status pages with size census** (one dated page per corpus text: size, witnesses, loss) — adoptable later, possibly absorbed by the method-page template.
3. **Per-source-tier reliability-and-filtering rationale** as a written section, so sessions stop re-deriving why a gloss class is trusted.
4. **Chronological evidence sequencing per sense** (semantic development separated from polysemy) — genuinely new layer for us; feasibility probe minted separately (OxAlpha, gated).

Method note: their glosses-need-attestations rule is our `_basis` rule under a different name — when auditing a register for trust discipline, look at the Tamil-exegetical lane's published method pages as the reference shape before inventing a new format.

_Dr. Mārcis Gasūns_

## §625 — the csl-websanlexicon build-template's `dictyear` is stale vs the LIVE Cologne deployment for at least 2 of 3 checked dicts, and Cologne's `getword.php` HTTP 500s (not 404) on any SLP1 key containing an avagraha apostrophe (30-08-2026, [H3762](https://github.com/gasyoun/Uprava/blob/main/handoffs/archive/H3762-Fable_Systema-Sanscriticum_slovar-cdsl-linkout-wave1_30.08.26.md), Sonnet 5 `claude-sonnet-5`)


**The trap.** [csl-websanlexicon/v02/makotemplates/web/webtc/dictinfo.php](https://github.com/sanskrit-lexicon/csl-websanlexicon/blob/main/v02/makotemplates/web/webtc/dictinfo.php)
and the checked-in `webbackup/<dict>/00/index.php` license links both encode
`dictyear` = **PWG 2013, AP90 2014, MW 2014** — these are the *csl-pywork build
inputs* baked into the repo template, not necessarily what the live site
currently serves. Live-fetching `getword.php` at each year (30-08-2026) showed
MW's `2014` still correct (verified real MW entries for "dharma" and
"saṃskṛta"), but **PWG and AP90 have since been redeployed under `2020`** —
`.../scans/PWGScan/2013/web/webtc/getword.php` and the AP90 equivalent both
silently fall back to a generic dictionary landing page (no error, no 404 —
just the wrong content) while `.../scans/PWGScan/2020/...` and
`.../scans/AP90Scan/2020/...` return genuine entries. A link-out or scraper
hardcoding the repo-template year without live-checking will ship dead links
that look like they loaded successfully (200 OK, real-looking HTML, just the
wrong page).

**Second trap, independent of the year issue.** `getword.php?key=<slp1>` on
**every** dictionary tested (MW/PWG/AP90) returns **HTTP 500** — not the
app-level `"not found: '<key>'"` message — for any SLP1 key containing an
avagraha apostrophe (`'`), e.g. `key=so%27ham`. Reproduced twice (deva and
roman `output`). The avagraha passes through IAST→SLP1 conversion unchanged
(both schemes use `'`), so a naive "resolvable = valid SLP1 alphabet" check
that allows `'` will build a guaranteed-dead link for any avagraha-bearing
headword.

**How to apply.** Before hardcoding a Cologne `getword.php`/`indexcaller.php`
URL for ANY dictionary: live-fetch it once per dict with a known headword and
confirm the response is a real entry, not a landing page or 500 — never trust
the csl-websanlexicon template's `dictyear` as current. Exclude avagraha
(`'`) keys from any SLP1-key resolvability gate; treat them as unresolved
rather than shipping the link. Reference implementation (both guards applied):
[Systema-Sanscriticum `app/Support/CdslLinkOut.php`](https://github.com/gasyoun/Systema-Sanscriticum/blob/main/app/Support/CdslLinkOut.php) +
[`config/dictionary_seo.php`](https://github.com/gasyoun/Systema-Sanscriticum/blob/main/config/dictionary_seo.php) (`cdsl.dictionaries` years).

> **Addendum 04-09-2026 (OxAlpha `opencode/z-ai/glm-5.3-flash`, [H3950](https://github.com/gasyoun/Uprava/blob/main/handoffs/archive/H3950-OxAlpha_csl-websanlexicon_dictyear-live-cologne-resync_02.09.26.md), fixed [sanskrit-lexicon/csl-websanlexicon#155](https://github.com/sanskrit-lexicon/csl-websanlexicon/pull/155)): the §625 year-staleness was NOT a 2-of-3 spot anomaly — it was 34 of 36 dictionaries.** A full probe of every dictionary in `v00/dictparms.py` (live `getword.php`, verdict asserted on entry CONTENT — `<table class='display'>` + headword in body, never on HTTP status per §564; probes spaced 8 s per §2) found **only MW (2014) and VCP (2020) correct at their encoded years**; the other 34 301-redirect to `<year>/web/` landing pages (200 OK, wrong content) or plain 404 (cae, ae, gst, bor, mci, pe, snp). All 34 corrected to `2020` in [`v00/dictparms.py`](https://github.com/sanskrit-lexicon/csl-websanlexicon/blob/main/v00/dictparms.py); the 35 `webbackup/*/00/index.php` "License of Digital Edition" links moved to `https://.../<UP>Scan/2020/web/<dict>header.xml` (year AND path shape — the old `<year>/downloads/` shape is 404 at 2020 for every dict, while the live 2020 home pages link the header relative to `web/`; MW's `2014/downloads/` link still serves and was left untouched). Post-change re-probe: **36/36 real entries** at the newly-encoded years. **Three transferable lessons.** (a) *A spot check of k dicts measures k dicts* — §625's "at least 2 of 3" phrasing invited a 2-file fix; the same probe loop over all 36 cost only ~25 gentle minutes and found 32 more stale rows, so probe the WHOLE parameter table whenever the failure mode is deployment-wide. (b) *Headword choice is the hidden half of the probe: 2020 kośa-style builds key headwords WITH visarga* (`vedaH`, `agniH` — `key=Darma` returns app-level `not found` against a perfectly live AP90 2020), name-indexes key compounds (`agniSAla` VEI, `Darmayuga` MCI, `lawa` KRM), and taking the k1 inventory from `csl-orig/v02/<dict>/<dict>.txt` instead of guessing `dharma` everywhere is what turned 12 would-be «unverified» rows into ENTRY proofs. (c) *A size floor in an entry classifier silently reclassifies short real entries*: CCS/MCI/PGN/YAT single-sense records are 741–990 B and were first marked UNKNOWN by a `>1000 B` heuristic — assert on structure (entry table + headword + no `not found`/landing markers), never on length.
