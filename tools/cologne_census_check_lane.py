#!/usr/bin/env python3
"""H8772 — scheduled ``--check`` canary for the Cologne entry census (v2).

H7228 shipped the v2 census (record-boundary attribution, 4,502,111 rows, entry
residual 0.12 %) together with a ``--check`` re-run that is byte-identical
against the pinned csl-orig clone. Determinism was real but proved only when a
human ran it, so a silent parser or clone drift could surface as a wrong number
in a dataset other documents already cite.

Two subcommands, two DIFFERENT failure classes (never conflated):

``run``      the canary tick. Fresh detached worktree off ``origin/master``
             (never the shared tree), a second detached worktree of the csl-orig
             clone pinned at ``PIN_SHA`` — the revision the shipped report was
             derived at, because the clone's own HEAD moves with every
             correction batch and that is corpus growth, not drift — then
             ``tools/cologne_entry_census.py --check`` from the fresh worktree.
             Writes a dated receipt + machine JSON into the lake and pages when
             the tick fired and did NOT pass.

``deadman``  inverted alarm-on-silence: a scheduled window that passed WITHOUT
             a tick. It reads the newest receipt's AGE and the lane's plist
             presence and nothing about the run's outcome (the last verdict is
             quoted as context only). It runs on its own label so it survives
             the lane's death.

Paging goes through Uprava ``tools/uprava_alert.sh`` («Вестник», MG 23-11-2026,
bot @samskrte_bot → «Отдел заботы») — the estate's ONE channel, with its own
delivery receipts in ``~/.local/state/uprava/uprava_alert.jsonl``. This lane
invents no bot and no chat, and keeps the estate's quiet-hours contract (awake
06–19 UTC, deferral logged, 6 h re-page floor per purpose).

Exit codes (also in the deploy README and the manifest row):

  run       0 check PASS · 1 check FAILED (a tick fired and did not pass)
            2 environment error (fetch/worktree/pin/report/clone missing)
            3 would-have-paged but quiet hours deferred · 5 already running
  deadman   0 fresh (no page) · 1 stale/missing and paged
            3 stale/missing but quiet hours deferred
            4 page delivery failed · 5 already running

Seams (bench/controls only; never set in a plist):
  CCC_LAKE, CCC_REPO, CCC_CLONE, CCC_PIN_SHA, CCC_WS_ROOT, CCC_LAUNCHAGENTS,
  CCC_ALERT, CCC_PYTHON, CCC_TOLERANCE_S, CCC_REPAGE_S, CCC_UTC_HOUR,
  CCC_DRY_RUN, CCC_NO_PAGE, CCC_KEEP

Design + arm/disarm/controls:
  tools/deploy/cologne-census-check/README.md
"""
from __future__ import annotations

import argparse
import sys

from cologne_census_check.config import REPO, cfg
from cologne_census_check.deadman import cmd_deadman, deadman_verdict
from cologne_census_check.lake import latest_receipt, lock, receipt_paths, rotate
from cologne_census_check.paging import awake, page
from cologne_census_check.parsing import parse_check_stdout
from cologne_census_check.pins import (  # noqa: F401  (re-exported contract)
    AWARE_FROM_H, AWARE_TO_H, DEADMAN_LABEL, DEADMAN_TOLERANCE_S, EXPECT_GZIP_SHA256,
    EXPECT_ROWS, HANDOFF, KEEP, LABEL, PIN_SHA, PIN_SHORT, REPAGE_FLOOR_S, REPORT_REL,
    SCHEMA,
)
from cologne_census_check.runner import (  # noqa: F401  (re-exported)
    WT_NAME_RE, claim_marker, cmd_run, env_broke, moved_invariants, remove_worktree,
)
from cologne_census_check.util import iso, utc_now


def main(argv: list[str]) -> int:
    # line buffering: under launchd stdout is a FILE, so the default block
    # buffering would leave the log empty for the whole ~15-minute tick — the
    # one surface the next repair session is told to start from.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", nargs="?", default="run", choices=("run", "deadman"))
    args = ap.parse_args(argv)
    c = cfg()
    print(f"=== {LABEL} / {args.command} · {iso(utc_now())} ===")
    print(f"repo={c['repo']} clone={c['clone']} pin={c['pin'][:8]} lake={c['lake']}")
    return cmd_run(c) if args.command == "run" else cmd_deadman(c)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
