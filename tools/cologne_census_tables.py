#!/usr/bin/env python3
"""Emit every table of the Cologne entry-correction report from the census TSV.

The report (reports/COLOGNE_YEARLY_ENTRY_CENSUS_2026-10-22.md) quotes counts
that must never be hand-tallied. This tool reads the committed
``reports/cologne_entry_census.tsv.gz`` and prints the markdown blocks the
report carries, plus the dataset fingerprints. Stdlib only; deterministic.

    python3 tools/cologne_census_tables.py
    python3 tools/cologne_census_tables.py --census reports/cologne_entry_census.tsv.gz --top 10
"""
import argparse
import collections
import gzip
import hashlib
import sys
from pathlib import Path

CORE_DICTS = ("mw", "mw72", "ap90", "pw", "pwg", "bhs")
REPO = Path(__file__).resolve().parents[1]


def load(path: Path):
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    return raw, [ln.split("\t") for ln in lines[1:]]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", type=Path,
                    default=REPO / "reports" / "cologne_entry_census.tsv.gz")
    ap.add_argument("--top", type=int, default=10, help="dictionary breadth rows")
    args = ap.parse_args()

    raw, rows = load(args.census)
    kind = collections.Counter(r[4] for r in rows)
    pairs = collections.Counter((r[1], r[2]) for r in rows)
    commits = {r[6] for r in rows}

    print("== headline ==")
    print(f"record-events: {len(rows):,} | add: {kind['add']:,} | mod: {kind['mod']:,} | "
          f"dicts: {len({r[1] for r in rows})} | commits: {len(commits):,} | "
          f"distinct records: {len(pairs):,}")
    print(f"events per record: {len(rows) / len(pairs):.2f}")
    print("busiest records: " + ", ".join(
        f"{d} L{l} {pairs[(d, l)]}" for (d, l), _ in pairs.most_common(3)))

    per_year = collections.defaultdict(collections.Counter)
    year_commits = collections.defaultdict(set)
    year_dicts = collections.defaultdict(set)
    for r in rows:
        per_year[r[0]]["entries"] += 1
        per_year[r[0]][f"kind_{r[4]}"] += 1
        year_commits[r[0]].add(r[6])
        year_dicts[r[0]].add(r[1])

    print("\n== per DC year ==")
    for y in sorted(per_year):
        c = per_year[y]
        print(f"| {y} | {len(year_commits[y]):,} | {len(year_dicts[y])} | {c['entries']:,} | "
              f"{c['kind_add']:,} | {c['kind_mod']:,} | "
              f"{100.0 * c['kind_add'] / c['entries']:.1f}% |")

    core = collections.defaultdict(int)
    for r in rows:
        if r[1] in CORE_DICTS:
            core[(r[0], r[1])] += 1
    print("\n== core dictionaries ==")
    for y in sorted(per_year):
        print(f"| {y} | " + " | ".join(f"{core.get((y, d), 0):,}" for d in CORE_DICTS) + " |")

    per_dict = collections.defaultdict(collections.Counter)
    dict_L = collections.defaultdict(set)
    for r in rows:
        per_dict[r[1]]["entries"] += 1
        per_dict[r[1]][f"kind_{r[4]}"] += 1
        dict_L[r[1]].add(r[2])
    print(f"\n== dictionary breadth (top {args.top}) ==")
    for d, c in sorted(per_dict.items(), key=lambda kv: -kv[1]["entries"])[:args.top]:
        print(f"| {d} | {c['entries']:,} | {c['kind_add']:,} | {c['kind_mod']:,} | "
              f"{len(dict_L[d]):,} |")

    issues = collections.Counter(r[5] for r in rows)
    with_issue = sum(v for k, v in issues.items() if k)
    print("\n== issue attribution ==")
    print(f"with issue: {with_issue:,} of {len(rows):,} ({100.0 * with_issue / len(rows):.1f}%)")
    for k, v in issues.most_common(args.top):
        print(f"| {'(none)' if not k else 'csl-corrections #' + k} | {v:,} |")

    churn = collections.Counter(pairs.values())
    print("\n== record churn ==")
    print(f"touched once: {churn[1]:,} ({100.0 * churn[1] / len(pairs):.1f}%) | "
          f"touched 5x: {churn[5]:,} | touched >=10x: {sum(v for k, v in churn.items() if k >= 10):,}")

    print("\n== fingerprints ==")
    print(f"plain sha256: {hashlib.sha256(raw).hexdigest()} ({len(raw) / 1e6:.1f} MB)")
    print(f"gzip  sha256: {hashlib.sha256(args.census.read_bytes()).hexdigest()} "
          f"({args.census.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    sys.exit(main())
