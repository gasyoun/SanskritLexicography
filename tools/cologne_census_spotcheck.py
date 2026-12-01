#!/usr/bin/env python3
"""Hand spot-check for the Cologne entry census (H7228, acceptance invariant 4).

For a deterministic sample of census rows ``(dc_year, dict, L, kind, commit)``
this tool asks the repository itself, not the parser: it locates the record's
line span in the commit's post-image blob, extracts the same span from the
pre-image, and reports whether the record's text actually changed in that commit.

Evidence per row: the first line of the post-image record (what the commit
left behind) and the pre-image counterpart, or ``ABSENT`` when the record did
not exist before. A row is CONFIRMED when the two spans differ and the record
belongs to the commit's changed file set; it is SUSPECT otherwise.

    python3 tools/cologne_census_spotcheck.py                 # 10 rows, markdown
    python3 tools/cologne_census_spotcheck.py --rows 10 --seed 7228
"""
import argparse
import gzip
import random
import re
import subprocess
import sys
from pathlib import Path

L_RE = re.compile(rb"^<L>([^<\s]+)")
REPO = Path(__file__).resolve().parents[1]
DEFAULT_CENSUS = REPO / "reports" / "cologne_entry_census.tsv.gz"
DEFAULT_CLONE = Path.home() / "Documents" / "GitHub" / "csl-orig"


def git(clone, *args, text=True):
    proc = subprocess.run(["git", "-C", str(clone), *args], capture_output=True, check=False)
    if proc.returncode not in (0, 1):
        raise SystemExit(f"git {' '.join(args)} failed: "
                         f"{proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout.decode("utf-8", "replace") if text else proc.stdout


def spans(blob: bytes):
    """{L_id: (start_index, end_index)} over the blob's lines."""
    out = {}
    lines = blob.split(b"\n")
    cur = None
    for i, line in enumerate(lines):
        m = L_RE.match(line)
        if m and not line.startswith(b"<LEND>"):
            cur = m.group(1).decode("utf-8", "replace")
            out[cur] = [i, i + 1]
        elif cur is not None:
            out[cur][1] = i + 1
    return {k: tuple(v) for k, v in out.items()}


def record_text(blob: bytes, span, limit=3):
    lines = blob.split(b"\n")[span[0]:min(span[0] + limit, span[1])]
    return " ⏎ ".join(ln.decode("utf-8", "replace") for ln in lines)[:220]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", type=Path, default=DEFAULT_CENSUS)
    ap.add_argument("--clone", type=Path, default=DEFAULT_CLONE)
    ap.add_argument("--rows", type=int, default=10)
    ap.add_argument("--seed", type=int, default=7228)
    ap.add_argument("--markdown", action="store_true", default=True)
    args = ap.parse_args()

    raw = gzip.decompress(args.census.read_bytes()).decode("utf-8")
    rows = [ln.split("\t") for ln in raw.splitlines()[1:]]
    rng = random.Random(args.seed)
    picks = sorted(rng.sample(range(len(rows)), args.rows))

    confirmed = 0
    print("| # | commit | dict | L | kind | record text after (post-image) | before (pre-image) | verdict |")
    print("|---|---|---|---|---|---|---|---|")
    for n, i in enumerate(picks, 1):
        _year, dictname, lid, _headword, kind, _iss, sha, _date = rows[i]
        changed = [p for p in git(args.clone, "show", "--name-only", "--format=",
                                  sha, "--", f"v02/{dictname}/").splitlines() if p]
        post_blob = post_sp = path = None
        for p in changed:
            blob = git(args.clone, "show", f"{sha}:{p}", text=False)
            sp = spans(blob)
            if lid in sp:
                post_blob, post_sp, path = blob, sp[lid], p
                break
        verdict = "SUSPECT"
        if post_blob is not None:
            try:
                pre = git(args.clone, "show", f"{sha}^:{path}", text=False)
            except SystemExit:
                pre = b""
            pre_span = spans(pre).get(lid)
            before = record_text(pre, pre_span) if pre_span else "ABSENT"
            after = record_text(post_blob, post_sp)
            if before != after:
                verdict = "CONFIRMED"
                confirmed += 1
        else:
            after = "RECORD NOT FOUND"
        print(f"| {n} | `{sha[:10]}` | {dictname} | {lid} | {kind} | {after[:120]} | "
              f"{before[:90]} | {verdict} |")

    print(f"\n{confirmed}/{args.rows} CONFIRMED against `git show` "
          f"(pre/post record text differ in the named commit)")
    return 0 if confirmed == args.rows else 1


if __name__ == "__main__":
    sys.exit(main())
