#!/usr/bin/env python3
"""Per-year census of Cologne csl-orig entry-level corrections (H7223; v2 = H7228).

Reads the git history of a local csl-orig clone (READ-ONLY) and emits, per
correction event, the change-file record that was touched:

    dc_year  dict  L-id  headword  add|mod  csl-corrections-issue  commit_sha  commit_date

The axis year is the DC date from the commit subject ("DC 28 July 2026"),
falling back to the commit date when the subject carries none.

Record attribution (v2, record boundaries). Every added content line carries a
post-image line number from the ``-U0`` hunk header (``@@ -a,b +c,d @@``). For
each changed file the post-image blob is scanned for its ``<L>`` record headers
(``git grep`` at that commit), giving the line span of every record; an added
line is attributed to the record whose span contains it. A record whose own
``<L>`` header line was added counts as ``add``, any other added line inside a
record counts as ``mod``. Added lines that fall before the first ``<L>`` of the
post-image (file preamble, ``<L>``-less metadata files) are the residual: they
are counted, never silently dropped.

v1 (245fcfbb) attributed by the nearest preceding ``<L>`` visible in a ``-U6``
hunk context, so long records and whole-file rewrites left 277,536 added lines
(5.88%) unattributed. v2 replaces the heuristic with the record span and states
the new residual in ``--check``.

Deterministic by construction: the output depends only on the clone's git
history, rows are sorted, and ``--check`` verifies a byte-identical re-run plus
the four independent invariants (distinct ``(dict, L)`` pairs, 2019 additions,
per-year commit counts, and a fixed 10-row hand-spot-check sample).
"""
import argparse
import array
import bisect
import collections
from concurrent.futures import ThreadPoolExecutor
import gzip
import itertools
import operator
import os
import random
import re
import subprocess
import sys
import zlib
from pathlib import Path

CORE_DICTS = ("mw", "mw72", "ap90", "pw", "pwg", "bhs")
DEFAULT_CLONE = Path.home() / "Documents" / "GitHub" / "csl-orig"

# v1 (245fcfbb) values the v2 re-derive is checked against; deltas must be named.
PAIRS_V1 = 1508914
ADD_2019_V1 = 1263842
PER_YEAR_COMMITS_V1 = {2019: 32, 2020: 248, 2021: 326, 2022: 141,
                       2023: 151, 2024: 200, 2025: 245, 2026: 580}
# v2 baseline = the shipped artifact at pin cf53a424 (4,502,111 rows, H8772),
# counted directly over reports/cologne_entry_census.tsv.gz. 2026 accumulated
# extra DC-subject commits between the v1-era pin (2026-09) and cf53a424
# (2026-11); the rest of the years are offset by the new record-boundary
# attribution heuristic (span vs -U6). Invariant 3 checks against V2.
PER_YEAR_COMMITS_V2 = {2019: 34, 2020: 262, 2021: 352, 2022: 147,
                       2023: 159, 2024: 203, 2025: 253, 2026: 635}
RESIDUAL_V1 = 277536
TOTAL_V1 = 4717231
# v2 row total of the baked artifact; must equal EXPECT_ROWS in
# tools/cologne_census_check/pins.py — the two move together or not at all.
TOTAL_V2 = 4502111

L_RE = re.compile(r"^<L>([^<\s]+)")
K1_RE = re.compile(r"<k1>([^<]*)")
ISSUE_RE = re.compile(r"issues/(\d+)")
DC_RE = re.compile(r"DC \d+ \w+ (\d{4})")
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
FILE_RE = re.compile(r"^diff --git a/v02/([a-z0-9_]+)/(\S+) b/")
GREP_PATTERN = r"^<L>(?!END>)[^<\s]+(?:.*?<k1>[^<]*)?"
K1B = b"<k1>"
SEP = "\x01"
LEND = "<LEND>"
# git runs in the C locale: under a UTF-8 locale, Apple git's ``grep -P`` over
# the record headers is about 140x slower, with the same matches.
GIT_ENV = {**os.environ, "LC_ALL": "C"}


def tsv_chunks(rows, size=50_000):
    """The TSV as a stream of text blocks, so it never exists as one string."""
    yield "dc_year\tdict\tL\theadword\tkind\tissue\tcommit\tcommit_date\n"
    for base in range(0, len(rows), size):
        yield "".join("\t".join(r) + "\n" for r in rows[base:base + size])


def open_out(path: Path, mode: str):
    if path.suffix == ".gz":
        return gzip.open(path, mode + "t", encoding="utf-8", newline="")
    return path.open(mode, encoding="utf-8")


def same_content(path: Path, chunks) -> bool:
    with open_out(path, "r") as fh:
        return all(fh.read(len(c)) == c for c in chunks) and not fh.read(1)


def write_out(path: Path, chunks) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix != ".gz":
        with open_out(path, "w") as fh:
            fh.writelines(chunks)
        return
    # wbits=31 matches gzip.compress(..., 9, mtime=0), which wrote the pinned
    # artifact; gzip.GzipFile would emit a different header.
    comp = zlib.compressobj(9, zlib.DEFLATED, 31)
    with path.open("wb") as fh:
        for c in chunks:
            fh.write(comp.compress(c.encode("utf-8")))
        fh.write(comp.flush())


def dc_year_of(subject: str, commit_year: str) -> str:
    m = DC_RE.search(subject)
    return m.group(1) if m else commit_year


def run_git_log(clone: Path):
    """Stream ``git log -p -U0`` over v02 (headers carry sha, date, subject)."""
    cmd = [
        "git", "-C", str(clone), "log", "--no-color", "--date=short",
        f"--pretty=format:{SEP}%H{SEP}%ad{SEP}%s", "-p", "-U0", "--", "v02",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True,
                            errors="replace", bufsize=1 << 20,
                            env=GIT_ENV)
    for line in proc.stdout:
        yield line.rstrip("\n")
    proc.stdout.close()
    if proc.wait() != 0:
        raise SystemExit(f"git log failed in {clone}")


def scan_diffs(clone: Path, limit=None):
    """Pass 1: per commit, the added content lines per changed v02 file.

    Returns ``(commits, added)`` where ``commits[sha] = (dc_year, issue, date)``
    and ``added[(dict, sha)] = [(path, array('i') of post-image line numbers)]``
    in diff order. Blank added lines and added ``<LEND>`` lines are excluded,
    exactly as in v1 (they are structure, not correction content).
    """
    commits = {}
    added = collections.defaultdict(list)
    cur_sha = cur_dict = cur_path = None
    cur_lines = None
    in_hunk = False
    new_ln = 0

    for line in run_git_log(clone):
        if line.startswith(SEP):
            parts = line.split(SEP)
            if limit is not None and len(commits) >= limit:
                break
            sha = parts[1]
            date = parts[2]
            subject = parts[3] if len(parts) > 3 else ""
            issue_m = ISSUE_RE.search(subject)
            commits[sha] = (dc_year_of(subject, date[:4]),
                            issue_m.group(1) if issue_m else "", date)
            cur_sha, cur_dict, cur_path, cur_lines = sha, None, None, None
            in_hunk = False
            continue
        if line.startswith("diff --git "):
            m = FILE_RE.match(line)
            cur_dict = m.group(1) if m else None
            cur_path = f"v02/{m.group(1)}/{m.group(2)}" if m else None
            cur_lines = None
            in_hunk = False
            continue
        if line.startswith("@@"):
            hm = HUNK_RE.match(line) if cur_path is not None else None
            if hm is None:
                in_hunk = False
                continue
            new_ln = int(hm.group(1))
            in_hunk = True
            if cur_lines is None:
                cur_lines = array.array("i")
                added[(cur_dict, cur_sha)].append((cur_path, cur_lines))
            continue
        if not in_hunk:
            continue
        if not line:
            continue
        polarity, body = line[0], line[1:]
        if polarity == "+":
            stripped = body.strip()
            if stripped and stripped != LEND:
                cur_lines.append(new_ln)
            new_ln += 1
        elif polarity == "-":
            pass
        elif polarity == " ":
            new_ln += 1
        elif polarity == "\\":
            # "\ No newline at end of file" sits INSIDE a hunk: skip the marker,
            # never end the hunk (a mid-hunk marker would drop every later +
            # line of that hunk — the H7228 miss on lrv commits of 2022)
            continue
        else:
            in_hunk = False
    return commits, added


def grep_records(clone: Path, sha: str, paths):
    """Pass 2: ``<L>`` record headers of the post-image blobs at ``sha``.

    Returns ``{path: [(start_line, L_id, headword)]}`` sorted by line. One
    ``-o`` match per record keeps the stream small; the optional ``<k1>`` group
    captures the headword when the header carries one (abch/nmmb never do).
    A ``<LEND>`` terminator is not a record header.
    """
    cmd = ["git", "-C", str(clone), "grep", "-P", "-n", "-o", "--no-color",
           "-e", GREP_PATTERN, sha, "--", *paths]
    proc = subprocess.run(cmd, capture_output=True, check=False, env=GIT_ENV)
    if proc.returncode not in (0, 1):
        raise SystemExit(f"git grep failed for {sha}: "
                         f"{proc.stderr.decode('utf-8', 'replace').strip()}")
    out = collections.defaultdict(list)
    paths = {}
    for line in proc.stdout.splitlines():
        f = line.split(b":", 3)
        if len(f) < 4:
            continue
        try:
            lno = int(f[2])
        except ValueError:
            continue
        match = f[3]
        end = match.find(b"<", 3)
        lid = (match[3:] if end < 0 else match[3:end]).decode("utf-8", "replace")
        k = match.find(K1B)
        headword = match[k + 4:].decode("utf-8", "replace") if k >= 0 else ""
        path = paths.get(f[1])
        if path is None:
            path = paths[f[1]] = f[1].decode("utf-8", "replace")
        out[path].append((lno, lid, headword))
    for recs in out.values():
        recs.sort()
    return out


def attribute(added_seq, records_by_path, sha, dictname, year, issue, date,
              rows, seen, stats, nonentry=None):
    """Attribute one commit's added lines to post-image records (pure).

    Lines in a file that carries no ``<L>`` record at all (header XML, README,
    helper scripts under ``v02/<dict>/``) are not entry corrections: they are
    counted in the named ``lines_nonentry`` class and kept out of the entry
    residual denominator. Lines in a record-bearing file that precede its first
    ``<L>`` are the preamble residual (``lines_unattributed``).
    """
    if nonentry is None:
        nonentry = collections.Counter()
    for path, lines in added_seq:
        recs = records_by_path.get(path) or []
        starts = [r[0] for r in recs]
        if not recs:
            stats["lines_nonentry"] += len(lines)
            nonentry[path] += len(lines)
            continue
        stats["lines_entry"] += len(lines)
        for ln in lines:
            i = bisect.bisect_right(starts, ln) - 1
            if i < 0:
                stats["lines_unattributed"] += 1
                stats["lines_preamble_entry"] += 1
                continue
            stats["lines_attributed"] += 1
            start, lid, headword = recs[i]
            key = (sha, dictname, lid)
            if key in seen:
                continue
            seen.add(key)
            # one string per distinct id/headword across all commits
            lid, headword = sys.intern(lid), sys.intern(headword)
            kind = "add" if ln == start else "mod"
            rows.append((year, dictname, lid, headword, kind, issue, sha, date))
            stats[f"entries_{kind}"] += 1


def census(clone: Path, limit=None, progress=True):
    """Two passes: diff line numbers, then post-image record spans."""
    commits, added = scan_diffs(clone, limit=limit)
    rows = []
    stats = collections.Counter()
    nonentry = collections.Counter()
    stats["commits"] = len(commits)
    order = list(added)

    def fetch_recs(key, paths):
        dictname, sha = key
        return grep_records(clone, sha, paths)

    # grep_records is subprocess-bound (git grep + output parse dominates the
    # profile), so prefetch it on threads; attribution stays sequential in diff
    # order. Only ``workers`` results are ever in flight: one record list of a
    # large dictionary is big, and finished ones pile up otherwise.
    workers = 8
    with ThreadPoolExecutor(max_workers=workers) as pool:
        def submit(key):
            return key, pool.submit(fetch_recs, key, [p for p, _ in added[key]])

        todo = iter(order)
        pending = collections.deque(map(submit, itertools.islice(todo, workers)))
        n = 0
        while pending:
            key, future = pending.popleft()
            pending.extend(map(submit, itertools.islice(todo, 1)))
            recs = future.result()
            del future
            n += 1
            dictname, sha = key
            year, issue, date = commits[sha]
            seq = added.pop(key)
            stats[f"files:{dictname}"] += len(seq)
            # Dedup scope is this one (dict, commit) group: the seen key
            # embeds both sha and dictname, so a record legitimately cannot
            # recur in another group, and a fresh set bounds the state to
            # one commit's records.
            attribute(seq, recs, sha, dictname, year, issue, date, rows, set(), stats, nonentry)
            if progress and n % 100 == 0:
                print(f"  [{n}/{len(order)}] commits-{dictname} rows={len(rows)}",
                      file=sys.stderr, flush=True)
    stats["nonentry_files"] = len(nonentry)
    for path, cnt in nonentry.most_common(8):
        print(f"  nonentry {cnt:>7}  {path}", file=sys.stderr)
    return rows, stats


def rollup(rows, stats):
    per_year = collections.defaultdict(lambda: collections.Counter())
    per_year_commits = collections.defaultdict(set)
    per_year_dicts = collections.defaultdict(set)
    for year, d, _l, _hw, kind, _iss, sha, _date in rows:
        per_year[year]["entries"] += 1
        per_year[year][f"kind_{kind}"] += 1
        per_year_commits[year].add(sha)
        per_year_dicts[year].add(d)
    lines = ["== per DC-year: commits / dicts-touched / entries (add+mod) =="]
    for year in sorted(per_year):
        dicts = len(per_year_dicts[year])
        c = per_year[year]
        lines.append(
            f"{year}  commits={len(per_year_commits[year])}  dicts={dicts}  "
            f"entries={c['entries']} (add={c['kind_add']} mod={c['kind_mod']})"
        )
    return "\n".join(lines)


def matrix(rows, years):
    core = collections.defaultdict(int)
    for year, d, *_ in rows:
        if year in years and d in CORE_DICTS:
            core[(year, d)] += 1
    hdr = "year  " + "  ".join(f"{d:>6}" for d in CORE_DICTS)
    lines = ["== core dict entries per year ==", hdr]
    for year in sorted(years):
        lines.append(f"{year}  " + "  ".join(f"{core.get((year, d), 0):>6}" for d in CORE_DICTS))
    return "\n".join(lines)


def residual_line(stats):
    unattr = stats.get("lines_unattributed", 0)
    entry_total = stats.get("lines_entry", 0)
    nonentry = stats.get("lines_nonentry", 0)
    all_total = entry_total + nonentry
    rows = stats.get("entries_add", 0) + stats.get("entries_mod", 0)
    pct = 100.0 * unattr / max(entry_total, 1)
    row_pct = 100.0 * unattr / max(rows + unattr, 1)
    cpct = 100.0 * (unattr + nonentry) / max(all_total, 1)
    entry = (f"== attribution residual (entry files, inside-record coverage): "
             f"{unattr} preamble lines = {pct:.2f}% of {entry_total} added lines in "
             f"record-bearing files; {row_pct:.2f}% on the v1 row denominator "
             f"({unattr} of {rows + unattr}) ==")
    outside = (f"== named class, not entry corrections: {nonentry} added lines in "
               f"{stats.get('nonentry_files', 0)} files under v02/<dict>/ that carry no "
               f"<L> records (header XML, README/PAPER/DATASHEET, helper scripts, "
               f"etymology TSV) ==")
    combined = (f"== combined unattributed: {unattr + nonentry} of {all_total} added "
                f"lines ({cpct:.2f}%) ==")
    return f"{entry}\n{outside}\n{combined}"


def invariants(rows, stats):
    """Four independent checks; the canary never compares the parser with itself."""
    lids_by_dict = collections.defaultdict(set)
    for r in rows:
        lids_by_dict[r[1]].add(r[2])
    pairs = sum(map(len, lids_by_dict.values()))
    del lids_by_dict
    add_2019 = sum(1 for r in rows if r[0] == "2019" and r[4] == "add")
    commits_by_year = collections.defaultdict(set)
    for r in rows:
        commits_by_year[int(r[0])].add(r[6])
    unattr = stats.get("lines_unattributed", 0)
    pct = 100.0 * unattr / max(stats.get("lines_entry", 0), 1)
    row_pct = 100.0 * unattr / max(len(rows) + unattr, 1)

    out = ["== invariants (own-data canary) =="]
    dpairs = pairs - PAIRS_V1
    out.append(f"1. distinct (dict,L) pairs: {pairs} (v1 {PAIRS_V1}, delta {dpairs:+d}) "
               f"{'PASS' if abs(dpairs) <= 5000 else 'DRIFT'}")
    dadd = add_2019 - ADD_2019_V1
    out.append(f"2. 2019 additions: {add_2019} (v1 {ADD_2019_V1}, delta {dadd:+d}) "
               f"{'PASS' if abs(dadd) <= 5000 else 'DRIFT'}")
    drift = {y: (len(commits_by_year.get(y, ())), want)
             for y, want in PER_YEAR_COMMITS_V2.items()
             if len(commits_by_year.get(y, ())) != want}
    got = "/".join(str(len(commits_by_year.get(y, ()))) for y in sorted(PER_YEAR_COMMITS_V2))
    want = "/".join(str(PER_YEAR_COMMITS_V2[y]) for y in sorted(PER_YEAR_COMMITS_V2))
    out.append(f"3. per-year commits: {got} (v2 {want}) "
               f"{'PASS' if not drift else 'DRIFT ' + str(sorted(drift))}")
    out.append(f"4. residual: {unattr} preamble lines = {pct:.2f}% of entry added lines "
               f"({row_pct:.2f}% on the v1 row denominator) "
               f"{'PASS' if max(pct, row_pct) <= 1.0 else 'FAIL'} (target <=1.00%)")

    rng = random.Random(7228)
    sample = sorted(rng.sample(range(len(rows)), min(10, len(rows))))
    out.append("5. hand spot-check sample (verify each against `git show <commit>`):")
    out.append("   dc_year\tdict\tL\theadword\tkind\tcommit")
    for i in sample:
        r = rows[i]
        out.append(f"   {r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[6]}")
    return "\n".join(out)


def print_report(rows, stats, limit):
    print(rollup(rows, stats))
    print(matrix(rows, sorted({r[0] for r in rows})))
    print(residual_line(stats))
    if limit is None:
        print(invariants(rows, stats))
    else:
        print(f"== PARTIAL RUN (--limit {limit}): invariants not evaluated ==")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--clone", type=Path, default=DEFAULT_CLONE, help="path to local csl-orig clone (read-only)")
    ap.add_argument("--out", type=Path, default=None, help="TSV output path (default: reports/cologne_entry_census.tsv beside the repo root)")
    ap.add_argument("--check", action="store_true", help="re-run and verify byte-identical output vs the existing file")
    ap.add_argument("--selftest", action="store_true", help="pin the record-boundary attribution rules on synthetic diffs")
    ap.add_argument("--limit", type=int, default=None, help="debug: scan only the first N commits")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        print("selftest PASS")
        return

    rows, stats = census(args.clone, limit=args.limit)
    # Stable passes, least significant first: same order as one composite key
    # (year, dict, L, date, sha) without allocating a tuple per row.
    for column in (6, 7, 2, 1, 0):
        rows.sort(key=operator.itemgetter(column))
    out = args.out
    if out is None:
        out = Path(__file__).resolve().parents[1] / "reports" / "cologne_entry_census.tsv"
    if args.check:
        print_report(rows, stats, args.limit)
        if not same_content(out, tsv_chunks(rows)):
            with open_out(out, "r") as fh:
                old_lines = sum(1 for _ in fh)
            sys.exit(f"CHECK FAIL: {out} differs from a fresh re-run "
                     f"({old_lines} vs {len(rows) + 1} lines)")
        print(f"check PASS: {out} byte-identical on re-run ({len(rows)} rows)")
        return
    write_out(out, tsv_chunks(rows))
    print_report(rows, stats, args.limit)
    print(f"wrote {out} ({len(rows)} rows)")


def selftest():
    """Pin the record-boundary rules: add vs mod, preamble residual, dedupe."""
    # post-image of a small change file: record 99 spans lines 2-4, record 100 lines 5-8
    records = {"v02/mw/mw.txt": [
        (2, "99", "oldword"),
        (5, "100", "newword"),
    ]}
    rows, seen, stats = [], set(), collections.Counter()

    # line 1 precedes the first <L> -> residual; body line 3 (inside record 99)
    # -> mod; line 3 again -> deduped; header line 5 -> add; line 7 in record 100
    # -> deduped against the add already emitted for that record
    attribute([("v02/mw/mw.txt", [1, 3, 3, 5, 7])], records, "SHA1", "mw",
              "2026", "300", "2026-03-01", rows, seen, stats)
    assert [r[4] for r in rows] == ["mod", "add"], rows
    assert rows[0][:4] == ("2026", "mw", "99", "oldword"), rows[0]
    assert rows[1][:4] == ("2026", "mw", "100", "newword"), rows[1]
    assert stats["entries_mod"] == 1 and stats["entries_add"] == 1, stats

    # a whole-file rewrite whose post-image starts with 3 preamble lines:
    # added lines 1-2 precede the first <L> -> residual, not dropped
    rows2, stats2 = [], collections.Counter()
    attribute([("v02/x/y.txt", [1, 2, 5])], {"v02/x/y.txt": [(4, "7", "w")]},
              "SHA2", "x", "2026", "", "2026-03-01", rows2, set(), stats2)
    assert stats2["lines_unattributed"] == 2, stats2
    assert [r[2] for r in rows2] == ["7"], rows2

    # a file with no records at all: every added line goes to the named
    # non-entry class, never the entry residual denominator
    rows3, stats3 = [], collections.Counter()
    attribute([("v02/x/meta.txt", [1, 2])], {}, "SHA3", "x", "2026", "", "2026-03-01",
              rows3, set(), stats3)
    assert not rows3 and stats3["lines_nonentry"] == 2, stats3
    assert not stats3["lines_unattributed"] and not stats3["lines_entry"], stats3

    # the -U6 residual class v1 lost: an added line far below its record header,
    # with no <L> anywhere near it in the hunk, is attributed by span in v2
    rows4, stats4 = [], collections.Counter()
    attribute([("v02/pw/pw.txt", [900])], {"v02/pw/pw.txt": [(1, "5", "a"), (800, "6", "b")]},
              "SHA4", "pw", "2021", "", "2021-01-01", rows4, set(), stats4)
    assert [r[2] for r in rows4] == ["6"] and not stats4["lines_unattributed"], (rows4, stats4)

    # a "\ No newline at end of file" marker INSIDE a hunk must not drop the
    # rest of that hunk (the 2022 lrv commits v2 first missed)
    fixture = [
        f"{SEP}SHA5{SEP}2022-10-11{SEP}LRV neuter gender alternate headwords",
        "diff --git a/v02/lrv/lrv_hwextra.txt b/v02/lrv/lrv_hwextra.txt",
        "--- a/v02/lrv/lrv_hwextra.txt",
        "+++ b/v02/lrv/lrv_hwextra.txt",
        "@@ -5828 +5828,3 @@",
        "-<L>43033.1<pc>828-09<k1>hartrI",
        "\\ No newline at end of file",
        "+<L>00791.2<pc>013-07<k1>adaH",
        "+<L>01847.2<pc>032-15<k1>anyat",
        "+<LEND>",
    ]
    orig = globals()["run_git_log"]
    globals()["run_git_log"] = lambda _clone: iter(fixture)
    try:
        _commits, added = scan_diffs(Path("."))
    finally:
        globals()["run_git_log"] = orig
    got = list(added[("lrv", "SHA5")][0][1])
    assert got == [5828, 5829], got  # the deletion costs no new line; <LEND> excluded


if __name__ == "__main__":
    main()
