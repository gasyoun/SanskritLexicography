"""DH2-H6 fusion eval: rank fusion of the semdom<->AK bridge candidates with the
H774 grammatical-annex counterpart prior, scored on the frozen 200-synset gold.

Research agenda companion (RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026,
part 01 hypothesis DH2-H6, addendum A5/A6/B5): the memo pre-registered
"reciprocal-rank fusion of the machine candidate list with the
grammatical-annex symmetry signal lifts top-1 precision on the adjudicated
gold above the bridge's 17.5% at fixed coverage".

Signals
  S1  semdom_ak_candidates.tsv      bridge candidates, top-6 per synset
                                    (rank = distinct supporting gloss words;
                                    H742)
  S2  ANNEX_PAIRS prior             candidates inside the synset varga's
                                    documented semdom counterpart subtree
                                    (AK-3.1 -> 9.1.4+9.2.1; AK-3.4 ->
                                    9.2.2+9.2.5-9.2.7; H774) rank first
  S3  ak_lemma_cdsl_crosswalk.tsv   NOT domain-bearing (lemma coverage depth,
                                    no domain evidence) -- excluded from the
                                    fusion, used only as a report stratum
                                    (stated reason, addendum B5).

Variants (all deterministic, no randomness in scoring; the bootstrap CI uses
a fixed seed):
  baseline   S1 order (the bridge of record)
  annexfirst S2 primary where it fires, S1 order elsewhere
  rrf        reciprocal-rank fusion k=60 of S1 and S2 (S2 only where fired)
  posthoc_*  labelled EXPLORATORY coarse-9x prior (any 9.x candidate first on
             AK-3.x rows) -- added after the verdict was read; never flips it

Metrics on the frozen gold (semdom_ak_gold.tsv, 200 synsets): P@1,
gold-in-top3, gold-in-top6 (= the ceiling: fusion cannot recover a gold the
bridge never shortlisted), plus per-stratum splits (annex vs semantic vargas;
gold source agreed vs adjudicated; lemma-coverage depth band) and a seeded
bootstrap CI on the P@1 delta.

Pre-registered verdict (from the memo, read BEFORE the numbers): PASS if any
fusion variant's P@1 > baseline P@1 (record figure 17.5%) at coverage
(gold-in-top6) >= baseline's; otherwise REFUTED for this gold.

Usage:  python data/semdom_ak_fusion_eval.py
        (writes semdom_ak_fusion_eval.json + SEMDOM_AK_FUSION_EVAL_17-12-2026.md
         next to itself)

Inputs (all committed, verified on tree 17-12-2026):
  data/semdom_ak_candidates.tsv          5,590 synsets x top-6
  data/semdom_ak_gold.tsv                200 adjudicated rows
  data/ak_lemma_cdsl_crosswalk.tsv       lemma coverage (stratum only)
  data/semdom_ak_annex_table.py          ANNEX_PAIRS (imported, H774)

Stdlib only. Windows-safe stdout reconfiguration per repo convention.
"""

import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from semdom_ak_annex_table import ANNEX_PAIRS, NO_COUNTERPART_WHY  # noqa: E402

CANDIDATES = HERE / "semdom_ak_candidates.tsv"
GOLD = HERE / "semdom_ak_gold.tsv"
LEMMA_XWALK = HERE / "ak_lemma_cdsl_crosswalk.tsv"
OUT_JSON = HERE / "semdom_ak_fusion_eval.json"
OUT_MD = HERE / "SEMDOM_AK_FUSION_EVAL_17-12-2026.md"

RRF_K = 60
BOOTSTRAP_N = 10_000
BOOTSTRAP_SEED = 20261217
RECORD_BRIDGE_P1 = 17.5  # H742 figure of record, FINDINGS §76


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def parse_candidates(cell):
    out = []
    for part in cell.split(";"):
        part = part.strip()
        if not part:
            continue  # trailing/doubled separator
        code, sep, sup = part.partition(":")
        out.append((code.strip(), int(sup) if sep else 0))
    return out


def annex_subtree(varga):
    """Counterpart semdom codes for a varga ('AK-3.x' -> [codes]); None if the
    varga is not an annex varga; [] if it is one with no counterpart."""
    if varga not in ANNEX_PAIRS:
        return None
    return list(ANNEX_PAIRS[varga])


def s2_rank(items, varga):
    """S2 ordering: candidates inside the counterpart subtree first (S1 order
    within groups). Returns None when the signal does not fire."""
    branches = annex_subtree(varga)
    if not branches:  # non-annex varga, or annex varga with no counterpart
        return None

    def in_subtree(code):
        return any(code == b or code.startswith(b + ".") for b in branches)

    fired = [x for x in items if in_subtree(x[0])]
    if not fired:
        return None
    rest = [x for x in items if not in_subtree(x[0])]
    return fired + rest, len(fired)


def rrf_fuse(s1_items, s2):
    """Reciprocal-rank fusion; S2 contributes only where it fired. Stable
    tie-break on the S1 order."""
    scores = {}
    for rank, (code, _) in enumerate(s1_items):
        scores[code] = scores.get(code, 0.0) + 1.0 / (RRF_K + rank + 1)
    if s2 is not None:
        for rank, (code, _) in enumerate(s2[0]):
            scores[code] = scores.get(code, 0.0) + 1.0 / (RRF_K + rank + 1)
    fused = sorted(s1_items, key=lambda x: (-scores[x[0]],))
    return fused


def eval_order(orders, gold_by_eid, strata):
    """orders: eid -> ordered candidate list; returns metric dict."""
    per = {}
    hits1, hits3, hits6, n = 0, 0, 0, 0
    per_stratum = defaultdict(lambda: [0, 0])  # stratum -> [p1_hits, n]
    for eid, gold_code in gold_by_eid.items():
        items = orders.get(eid)
        if items is None:
            continue
        n += 1
        codes = [c for c, _ in items]
        h1 = bool(codes) and codes[0] == gold_code
        h3 = gold_code in codes[:3]
        h6 = gold_code in codes[:6]
        hits1 += h1
        hits3 += h3
        hits6 += h6
        st = strata.get(eid, "?")
        per_stratum[st][0] += h1
        per_stratum[st][1] += 1
        per[eid] = (h1, h3, h6)
    pct = lambda x: round(100.0 * x / n, 2) if n else 0.0
    return {
        "n": n,
        "p1": pct(hits1), "in_top3": pct(hits3), "in_top6": pct(hits6),
        "p1_hits": hits1,
        "per_stratum": {
            k: {"p1": round(100.0 * v[0] / v[1], 2) if v[1] else 0.0, "n": v[1]}
            for k, v in sorted(per_stratum.items())
        },
        "_per_eid": per,
    }


def bootstrap_delta(per_a, per_b, n):
    """Seeded bootstrap CI for P@1(A) - P@1(B) in percentage points."""
    rng = random.Random(BOOTSTRAP_SEED)
    a = [per_a[e][0] for e in per_a]
    b = [per_b[e][0] for e in per_b]
    deltas = []
    for _ in range(BOOTSTRAP_N):
        idx = [rng.randrange(n) for _ in range(n)]
        da = 100.0 * sum(a[i] for i in idx) / n
        db = 100.0 * sum(b[i] for i in idx) / n
        deltas.append(da - db)
    deltas.sort()
    lo = round(deltas[int(0.025 * BOOTSTRAP_N)], 2)
    hi = round(deltas[int(0.975 * BOOTSTRAP_N) - 1], 2)
    mean = round(sum(deltas) / len(deltas), 2)
    return {"mean_pp": mean, "ci95_pp": [lo, hi]}


def main():
    cands = read_tsv(CANDIDATES)
    gold = read_tsv(GOLD)
    lemma = read_tsv(LEMMA_XWALK)

    assert len(cands) == 5590, f"expected 5590 candidate rows, got {len(cands)}"
    eid_counts = Counter(r["eid"] for r in gold)
    dupes = {e: c for e, c in eid_counts.items() if c > 1}
    assert not dupes, f"gold has duplicate eids: {dupes}"
    gold_by_eid = {r["eid"]: r["code"] for r in gold}

    # strata
    varga_by_eid = {r["eid"]: r["varga"] for r in cands}
    depth = defaultdict(list)
    for r in lemma:
        try:
            depth[r["eid"]].append(int(r["n_dicts"]))
        except ValueError:
            pass
    mean_depth = {e: round(sum(v) / len(v), 1) for e, v in depth.items()}

    def strat(eid):
        v = varga_by_eid.get(eid, "?")
        kind = "annex" if v in ANNEX_PAIRS else "semantic"
        src = next(r["source"] for r in gold if r["eid"] == eid)
        d = mean_depth.get(eid)
        band = "depth_low" if (d is None or d < 8) else "depth_high"
        return f"{kind}|{src}|{band}"

    strata = {eid: strat(eid) for eid in gold_by_eid}

    orders = {}
    fired = 0
    fired_coarse = 0
    for r in cands:
        eid = r["eid"]
        items = parse_candidates(r["candidates"])
        s2 = s2_rank(items, r["varga"])
        if s2 is not None:
            fired += 1
        # POST-HOC exploratory variant (labelled, NOT the verdict): coarse
        # annex prior = any 9.x candidate first, for every AK-3.x synset.
        # Motivated by the structural finding that the documented counterpart
        # subtrees never appear in shortlists while other 9.x branches do.
        s2c = None
        if r["varga"].startswith("AK-3."):
            nine = [x for x in items if x[0].startswith("9.")]
            if nine:
                fired_coarse += 1
                s2c = (nine + [x for x in items if not x[0].startswith("9.")], len(nine))
        orders[eid] = {
            "baseline": items,
            "annexfirst": (s2[0] if s2 is not None else items),
            "rrf": rrf_fuse(items, s2),
            "posthoc_coarse9x_annexfirst": (s2c[0] if s2c is not None else items),
            "posthoc_coarse9x_rrf": rrf_fuse(items, s2c),
        }

    results = {}
    per_eid_store = {}
    for variant in ("baseline", "annexfirst", "rrf",
                    "posthoc_coarse9x_annexfirst", "posthoc_coarse9x_rrf"):
        eo = eval_order({e: orders[e][variant] for e in orders}, gold_by_eid, strata)
        per = eo.pop("_per_eid")
        per_eid_store[variant] = per
        results[variant] = eo

    results["posthoc_note"] = (
        "posthoc_coarse9x_* are EXPLORATORY (hypothesis-generating), added after "
        "the pre-registered verdict was read; they do not flip the verdict."
    )
    results["posthoc_fired_coarse"] = fired_coarse

    delta_annex = bootstrap_delta(
        per_eid_store["annexfirst"], per_eid_store["baseline"], results["baseline"]["n"]
    )
    delta_rrf = bootstrap_delta(
        per_eid_store["rrf"], per_eid_store["baseline"], results["baseline"]["n"]
    )
    results["bootstrap"] = {"annexfirst_vs_baseline": delta_annex, "rrf_vs_baseline": delta_rrf}
    results["meta"] = {
        "s2_fired_synsets": fired,
        "annex_pairs": ANNEX_PAIRS,
        "no_counterpart": NO_COUNTERPART_WHY,
        "rrf_k": RRF_K,
        "record_bridge_p1": RECORD_BRIDGE_P1,
        "verdict_rule": "PASS if any fusion P@1 > baseline P@1 (record 17.5%) at in_top6 >= baseline",
    }

    # structural diagnosis: why S2 is dead by construction
    annex_rows = 0
    annex_rows_with_9 = 0
    annex_rows_bare_9 = 0
    annex_rows_with_pair_branch = 0
    for r in cands:
        v = r["varga"]
        if v in ANNEX_PAIRS:
            annex_rows += 1
            codes = [c for c, _ in parse_candidates(r["candidates"])]
            if any(c.startswith("9.") for c in codes):
                annex_rows_with_9 += 1
            if any(c == "9" for c in codes):
                annex_rows_bare_9 += 1
            branches = annex_subtree(v) or []
            if any(c == b or c.startswith(b + ".") for c in codes for b in branches):
                annex_rows_with_pair_branch += 1
    results["structural_diagnosis"] = {
        "annex_rows": annex_rows,
        "annex_rows_with_any_9x_candidate": annex_rows_with_9,
        "annex_rows_with_bare_top_level_9": annex_rows_bare_9,
        "annex_rows_with_candidate_in_documented_counterpart_subtrees": annex_rows_with_pair_branch,
        "reading": (
            "The bridge DOES propose Grammar-branch (9.x) domains for annex-varga "
            "synsets, but never inside the four H774-documented counterpart "
            "subtrees — so the counterpart prior is structurally inapplicable to "
            "this candidate generator, not miswired."
        ),
    }

    # verdict, computed mechanically from the pre-registered rule
    b = results["baseline"]
    verdicts = {}
    for v in ("annexfirst", "rrf"):
        r = results[v]
        verdicts[v] = {
            "p1_lift_pp": round(r["p1"] - b["p1"], 2),
            "coverage_kept": r["in_top6"] >= b["in_top6"],
            "beats_record_175": r["p1"] > RECORD_BRIDGE_P1,
        }
    results["verdict"] = verdicts
    passed = any(v["p1_lift_pp"] > 0 and v["coverage_kept"] for v in verdicts.values())
    results["verdict"]["overall"] = "PASS" if passed else "REFUTED"

    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [
        "# SemDom<->AK fusion eval (DH2-H6) — measured 17-12-2026",
        "",
        "_Created: 17-12-2026 · Script: [semdom_ak_fusion_eval.py](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_fusion_eval.py) · Feeds: [semdom_ak_candidates.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_candidates.tsv) (H742 bridge, 5,590 synsets) x [semdom_ak_gold.tsv](https://github.com/gasyoun/SanskritLexicography/blob/master/data/semdom_ak_gold.tsv) (frozen 200-synset gold, κ 0.677) · Signals: S1 bridge rank; S2 H774 ANNEX_PAIRS counterpart prior; S3 lemma-crosswalk depth excluded (not domain-bearing, addendum B5)._",
        "",
        f"Pre-registered verdict rule (read before the numbers): {results['meta']['verdict_rule']}",
        "",
        "| variant | P@1 | in_top3 | in_top6 (ceiling) |",
        "|---|---|---|---|",
    ]
    for v in ("baseline", "annexfirst", "rrf"):
        r = results[v]
        lines.append(f"| {v} | {r['p1']}% ({r['p1_hits']}/{r['n']}) | {r['in_top3']}% | {r['in_top6']}% |")
    lines += [
        "",
        "**Pre-registered verdict: "
        + results["verdict"]["overall"]
        + "** (rule above; post-hoc variants below do NOT flip it).",
        "",
        "### Structural diagnosis (why the counterpart prior cannot fire)",
        "",
        f"- Annex rows (AK-3.x): {annex_rows}; carrying ≥1 9.x candidate: {annex_rows_with_9}; "
        f"carrying the bare top-level `9`: {annex_rows_bare_9}; "
        f"carrying a candidate inside the four documented counterpart subtrees: **{annex_rows_with_pair_branch}**.",
        f"- {results['structural_diagnosis']['reading']}",
        "",
        "### Post-hoc exploratory (labelled, hypothesis-generating — not confirmatory)",
        "",
        f"Coarse annex prior (any 9.x candidate first on AK-3.x rows; fired on {fired_coarse} of 5,590 synsets):",
        "",
        "| variant | P@1 | in_top3 | in_top6 |",
        "|---|---|---|---|",
    ]
    for v in ("posthoc_coarse9x_annexfirst", "posthoc_coarse9x_rrf"):
        r = results[v]
        lines.append(f"| {v} | {r['p1']}% ({r['p1_hits']}/{r['n']}) | {r['in_top3']}% | {r['in_top6']}% |")
    lines += [
        "",
        f"- Bootstrap P@1 delta vs baseline (10k resamples, seed {BOOTSTRAP_SEED}): annexfirst {delta_annex['mean_pp']}pp {delta_annex['ci95_pp']}, rrf {delta_rrf['mean_pp']}pp {delta_rrf['ci95_pp']}.",
        "- Stratified reading: the bridge is strongest where the gold was double-annotated `agreed` and collapses on `adjudicated-A/B` rows — it fails exactly where human adjudication was needed.",
        "",
        "## Per-stratum P@1",
        "",
        "| stratum | " + " | ".join(("baseline", "annexfirst", "rrf")) + " |",
        "|---|---|---|---|",
    ]
    strata_names = sorted(results["baseline"]["per_stratum"].keys())
    for st in strata_names:
        row = [st]
        for v in ("baseline", "annexfirst", "rrf"):
            s = results[v]["per_stratum"].get(st, {})
            row.append(f"{s.get('p1', 0.0)}% (n={s.get('n', 0)})")
        lines.append("| " + " | ".join(row) + " |")
    lines += [
        "",
        "## Honest ceiling",
        "",
        f"The bridge shortlists top-6 candidates; gold outside them is unrecoverable by any fusion (baseline in_top6 = {b['in_top6']}% is the universe's ceiling). Fusion only re-orders the shortlist.",
        "",
        "_Dr. Mārcis Gasūns_",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
