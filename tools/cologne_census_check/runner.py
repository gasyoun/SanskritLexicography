"""H8772 — the tick: fresh worktree + pinned clone + `--check` + receipt + page.

Both ephemeral worktrees live under `~/cologne-census-wt/` — a PINNED RUNTIME
ROOT in Veche `tools/worktree_gc.py` (`PINNED_RUNTIME_ROOTS`, honored by
worktree_gc / worktree_salvage / worktree_ttl_sweep alike) — and are also
declared LIVE to those collectors. Measured 02-12-2026 on the first
two live ticks: the hourly `uprava-light-salvage-hourly` lane
(Veche `tools/worktree_salvage.py --apply`) removed them mid-run —
`[REMOVED] cologne-census-pin B1 content on origin at
salvage/cologne-census-pin@55e8addbd9 (verified)` — because a clean tree whose
content is on origin is exactly what that lane is built to reclaim. Moving the
tree out of `~/Documents/GitHub-worktrees/` was not enough: the collector
enumerates worktrees per REPOSITORY, so location is irrelevant.

A private `mkdtemp()` root does NOT help: the sweep enumerates worktrees per
REPOSITORY (`git worktree list`), so location alone changed nothing. The
contract is what this module satisfies, deliberately and not by accident:

  * the directory is named `<repo>-h8772-<pid>` — signal 4, "a live creator pid
    parsed from the canonical name", existence-only, so it holds for a tick of
    any length;
  * a `.claim` marker is written inside each tree — signal 2, "a .claim marker
    younger than 60 minutes"; belt and braces for a tick that outlives the
    name check's window.

The pin is additionally added with `--no-checkout` — `git log` and
`git grep <sha>` read the object store, so the 1 GB working-tree checkout was
never needed and the pin is one `.git` file plus that marker."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cologne_census_check.lake import latest_receipt, lock, receipt_paths, rotate
from cologne_census_check.paging import page
from cologne_census_check.parsing import parse_check_stdout
from cologne_census_check.pins import (
    EXPECT_GZIP_SHA256, EXPECT_ROWS, HANDOFF, LABEL, REPORT_REL, SCHEMA,
)
from cologne_census_check.util import (
    git, git_out, iso, sha256_file, utc_now,
)


def remove_worktree(repo: Path, path: Path | None) -> None:
    """Remove one worktree and prune — tolerant of a directory already gone."""
    if path is not None and path.exists():
        git("worktree", "remove", "--force", str(path), cwd=repo)
    git("worktree", "prune", cwd=repo)


# The census dies on an environment break, not on a data mismatch, when git
# cannot reach its own repository. Those two classes are never conflated: an
# environment break is ERROR (exit 2, "could not prove"), a content difference
# is FAIL (exit 1, "the numbers moved").
def moved_invariants(prev: dict, parsed: dict) -> list[str]:
    """Which drifted invariant VALUES changed since the previous receipt.

    A known, stable baseline gap is recorded, not paged. A value that moved is
    news (a parser change, a clone change, or a genuinely new drift) — it pages.
    """
    pairs = (("pairs", prev.get("pairs"), parsed["pairs"]),
             ("add_2019", prev.get("add_2019"), parsed["add_2019"]),
             ("per_year_commits", prev.get("per_year_commits"), parsed["per_year_commits"]),
             ("residual_pct", prev.get("residual_pct"), parsed["residual_pct"]))
    return [name for name, before, now in pairs if before is not None and before != now]


ENV_FAIL_SIGNS = ("git grep failed", "git log failed in", "cannot change to ")


def env_broke(blob: str) -> bool:
    return any(sign in blob for sign in ENV_FAIL_SIGNS)


# Veche tools/worktree_salvage.py `_DIR_PID_RE` — the canonical worktree name
# whose trailing pid the collector probes for liveness. Keeping the shape here
# is the difference between a 50-minute tick surviving and being reclaimed.
WT_NAME_RE = re.compile(r"^(?P<repo>.+)-h8772-(?P<pid>\d+)$")


def claim_marker(path: Path, note: str) -> None:
    """Signal 2 of the collector's liveness gate: a fresh `.claim` in the tree."""
    (path / ".claim").write_text(
        f"H8772 pid={os.getpid()} {iso(utc_now())} {note}\n", encoding="utf-8")


def _fail(c: dict, rec: dict, finish, text: str, note: str) -> int:
    rec["alert"] = page(c, "failure", text)
    return finish("ERROR", 2, note)


def cmd_run(c: dict) -> int:
    lake: Path = c["lake"]
    lake.mkdir(parents=True, exist_ok=True)
    held = lock(lake, "run")
    if held is None:
        print("SKIP: another run holds the lock")
        return 5

    started = utc_now()
    t0 = time.monotonic()
    stamp = started.strftime("%Y%m%dT%H%M%SZ")
    json_path, txt_path = receipt_paths(lake, stamp)
    rec: dict = {
        "schema": SCHEMA, "handoff": HANDOFF, "label": LABEL, "box": "mac",
        "run_started_at": iso(started), "run_finished_at": "", "duration_s": None,
        "verdict": "ERROR", "exit_code": 2,
        "pin_sha": c["pin"], "pin_short": c["pin"][:8],
        "report_rel": REPORT_REL, "expect_rows": EXPECT_ROWS,
    }
    out_parts: list[str] = []
    tmp_root: Path | None = None
    wt: Path | None = None
    pin_wt: Path | None = None
    repo: Path = c["repo"]

    def finish(verdict: str, code: int, note: str = "") -> int:
        rec["verdict"] = verdict
        rec["exit_code"] = code
        if note:
            rec["note"] = note
        rec["run_finished_at"] = iso(utc_now())
        rec["duration_s"] = round(time.monotonic() - t0, 1)
        body = "\n".join(out_parts)
        txt_path.write_text(body + "\n", encoding="utf-8")
        rec["receipt_txt"] = str(txt_path)
        payload = json.dumps(rec, indent=1, ensure_ascii=False) + "\n"
        json_path.write_text(payload, encoding="utf-8")
        (lake / "latest.json").write_text(payload, encoding="utf-8")
        (lake / "latest.receipt.txt").write_text(body + "\n", encoding="utf-8")
        dropped = rotate(lake, c["keep"])
        print(f"receipt: {json_path}")
        print(f"verdict: {verdict} exit={code} duration={rec['duration_s']}s"
              + (f" rotated={len(dropped)}" if dropped else ""))
        return code

    try:
        # 1. fresh detached worktree off origin/master — never the shared tree
        fetch = git("fetch", "--quiet", "origin", cwd=repo)
        if fetch.returncode != 0:
            print(f"FATAL: git fetch failed: {fetch.stderr.strip()}", file=sys.stderr)
            return _fail(c, rec, finish,
                         f"🔴 H8772 Cologne census-check: git fetch failed in {repo} "
                         f"({fetch.stderr.strip()[:200]})", "fetch failed")

        c["ws_root"].mkdir(parents=True, exist_ok=True)
        tmp_root = Path(tempfile.mkdtemp(prefix="run-", dir=c["ws_root"]))
        rec["temp_root"] = str(tmp_root)
        pid = os.getpid()
        wt = tmp_root / f"SanskritLexicography-h8772-{pid}"
        added = git("worktree", "add", "--detach", str(wt), "origin/master", cwd=repo)
        if added.returncode != 0:
            print(f"FATAL: worktree add failed: {added.stderr.strip()}", file=sys.stderr)
            wt = None
            return _fail(c, rec, finish,
                         "🔴 H8772 Cologne census-check: worktree add failed "
                         f"({added.stderr.strip()[:200]})", "worktree add failed")

        claim_marker(wt, "census-check tick (fresh checkout of origin/master)")

        report = wt / REPORT_REL
        tool = wt / "tools" / "cologne_entry_census.py"
        if not report.is_file():
            print(f"FATAL: shipped report missing in the fresh worktree: {report}",
                  file=sys.stderr)
            return _fail(c, rec, finish,
                         "🔴 H8772 Cologne census-check: " + REPORT_REL +
                         " missing at origin/master — nothing to compare against",
                         "report missing")

        # 2. pinned clone: the report was derived at PIN_SHA; the clone's HEAD
        #    moves with every correction batch — corpus growth is not drift.
        clone: Path = c["clone"]
        if not clone.is_dir():
            print(f"FATAL: csl-orig clone missing: {clone}", file=sys.stderr)
            return _fail(c, rec, finish,
                         f"🔴 H8772 Cologne census-check: csl-orig clone missing at {clone}",
                         "clone missing")

        rec["corpus_head"] = git_out("rev-parse", "HEAD", cwd=clone)
        rec["corpus_head_short"] = rec["corpus_head"][:8]
        rec["corpus_ahead_v02_commits"] = int(
            git_out("rev-list", "--count", f"{c['pin']}..HEAD", "--", "v02", cwd=clone) or 0)
        rec["corpus_ahead"] = bool(rec["corpus_ahead_v02_commits"])
        rec["report_sha256"] = sha256_file(report)
        rec["report_sha256_matches_pin"] = rec["report_sha256"] == EXPECT_GZIP_SHA256

        pin_wt = tmp_root / f"csl-orig-h8772-{pid}"
        pin = git("worktree", "add", "--detach", "--no-checkout", str(pin_wt),
                  c["pin"], cwd=clone)
        if pin.returncode != 0:
            print(f"FATAL: pinned worktree failed: {pin.stderr.strip()}", file=sys.stderr)
            pin_wt = None
            return _fail(c, rec, finish,
                         f"🔴 H8772 Cologne census-check: pinned worktree at "
                         f"{c['pin'][:8]} failed ({pin.stderr.strip()[:200]})",
                         "pin worktree failed")
        claim_marker(pin_wt, "census-check pinned clone (--no-checkout, object store only)")
        rec["pin_worktree"] = str(pin_wt)
        rec["pin_worktree_head"] = git_out("rev-parse", "HEAD", cwd=pin_wt)
        rec["worktree"] = str(wt)
        rec["worktree_head"] = git_out("rev-parse", "HEAD", cwd=wt)

        # 3. the check itself, from the fresh worktree
        if not (pin_wt / ".git").exists():
            print(f"FATAL: pinned worktree disappeared before the check: {pin_wt}",
                  file=sys.stderr)
            return _fail(c, rec, finish,
                         "🔴 H8772 Cologne census-check ENVIRONMENT: the pinned worktree "
                         f"{pin_wt} vanished before the check could start — nothing was proven",
                         "pin worktree vanished (environment)")
        cmd = [c["python"], str(tool), "--check", "--out", str(report),
               "--clone", str(pin_wt)]
        print(f"$ {' '.join(cmd)}", flush=True)
        proc = subprocess.run(cmd, cwd=str(wt), capture_output=True, text=True)
        out_parts.extend([proc.stdout.rstrip("\n"), proc.stderr.rstrip("\n")])
        sys.stdout.write(proc.stdout or "")
        sys.stderr.write(proc.stderr or "")
        rec["check_exit"] = proc.returncode

        parsed = parse_check_stdout((proc.stdout or "") + "\n" + (proc.stderr or ""))
        rec["check"] = parsed
        rec["row_count"] = parsed["row_count"]
        rec["invariants"] = {
            "pairs": parsed["pairs"], "pairs_delta": parsed["pairs_delta"],
            "add_2019": parsed["add_2019"], "add_2019_delta": parsed["add_2019_delta"],
            "per_year_commits": parsed["per_year_commits"],
            "residual_pct": parsed["residual_pct"],
            "residual_row_pct": parsed["residual_row_pct"],
            "all_pass": parsed["invariants_all_pass"],
        }
        rec["sample_digest"] = parsed["sample_digest"]
        rec["sample_rows"] = parsed["sample_rows"]

        blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if env_broke(blob) and not parsed["check_pass"] and not parsed["check_fail_reason"]:
            print("ENVIRONMENT: the census could not reach its own repository — "
                  "not a content mismatch", file=sys.stderr)
            return _fail(c, rec, finish,
                         "🔴 H8772 Cologne census-check ENVIRONMENT: the census could not "
                         f"read the pinned clone {pin_wt} (exit {proc.returncode}) — nothing "
                         f"was proven · receipt {json_path}",
                         "environment break: git could not reach the pinned clone")

        reasons = []
        if proc.returncode != 0:
            reasons.append(f"check exit {proc.returncode}")
        if not parsed["check_pass"]:
            reasons.append(parsed["check_fail_reason"] or "no 'check PASS' line")
        if parsed["row_count"] != EXPECT_ROWS:
            reasons.append(f"rows {parsed['row_count']} != pinned {EXPECT_ROWS}")
        if not rec["report_sha256_matches_pin"]:
            reasons.append(f"report gzip sha256 {rec['report_sha256'][:12]}… != pinned "
                           f"{EXPECT_GZIP_SHA256[:12]}… (stale pin constants?)")
        if not reasons:
            # Byte-identity + row count + artifact sha ARE the canary: they answer
            # "does the shipped number still reproduce". The four invariants are
            # recorded verbatim beside them, but a DRIFT is not automatically a red
            # tick — invariant 3 (per-year commits) compares against constants baked
            # into the TOOL, and measured 02-12-2026 those constants do not describe
            # the shipped artifact at all (all eight years differ while rows, pairs
            # and 2019-addition counts match exactly). A stable, named drift is a
            # receipt field; a CHANGED drift is news and pages. Never silent either way.
            drift = {
                "pairs": parsed["pairs_verdict"], "add_2019": parsed["add_2019_verdict"],
                "per_year_commits": parsed["per_year_verdict"],
                "residual": parsed["residual_verdict"],
            }
            drifted = {k: v for k, v in drift.items() if v != "PASS"}
            rec["invariants_drift"] = drifted
            if not drifted:
                return finish("PASS", 0)
            prev = latest_receipt(lake)[1].get("invariants") or {}
            moved = moved_invariants(prev, parsed)
            rec["invariants_drift_changed"] = sorted(moved)
            if moved or not prev:
                rec["alert"] = page(
                    c, "drift",
                    f"⚠ H8772 Cologne census-check: byte-identical at {c['pin'][:8]} "
                    f"({parsed['row_count']} rows) but invariant drift CHANGED "
                    f"({', '.join(sorted(moved)) or 'first run'}) — per-year commits "
                    f"{parsed['per_year_commits']} · receipt {json_path}")
            return finish("PASS_DRIFT", 0, "; ".join(
                f"{k}={v}" for k, v in sorted(drifted.items())))

        why = "; ".join(reasons)
        rec["alert"] = page(c, "failure",
                            f"🔴 H8772 Cologne census-check FAILED on the pinned clone "
                            f"{c['pin'][:8]}: {why[:300]} · receipt {json_path}")
        if not rec["alert"]["delivered"] and rec["alert"]["deferred"]:
            return finish("FAIL", 3, why)
        return finish("FAIL", 1, why)
    finally:
        remove_worktree(c["clone"], pin_wt)
        remove_worktree(repo, wt)
        if tmp_root is not None:
            shutil.rmtree(tmp_root, ignore_errors=True)
        held.close()
