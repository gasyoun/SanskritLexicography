"""H8772 — the deadman: silence, NOT failure.

A tick that fired and did not pass is the runner's business. This module owns
the other class: a scheduled window that passed WITHOUT a tick. It therefore
reads the newest receipt's AGE and the lane's plist presence, and nothing about
the run's outcome — the last verdict is quoted in the page as context only.
"""
from __future__ import annotations

from pathlib import Path

from cologne_census_check.lake import latest_receipt, lock
from cologne_census_check.paging import page
from cologne_census_check.pins import LABEL
from cologne_census_check.util import parse_iso, utc_now


def deadman_verdict(latest: dict, age_s: float | None, tolerance_s: int,
                    plist_present: bool) -> tuple[bool, str]:
    """(tripped, why) — age + lane presence only, never the previous verdict."""
    if not plist_present:
        return True, "lane plist missing from LaunchAgents (booted out / never armed)"
    if not latest:
        return True, "no receipt in the lake (the lane has never ticked here)"
    if age_s is None:
        return True, "newest receipt carries no parseable run_started_at"
    if age_s > tolerance_s:
        return True, (f"no tick for {age_s / 3600:.1f} h "
                      f"(tolerance {tolerance_s / 3600:.0f} h) — a scheduled window "
                      "passed without a run")
    return False, (f"fresh: last tick {age_s / 3600:.1f} h ago "
                   f"(tolerance {tolerance_s / 3600:.0f} h)")


def cmd_deadman(c: dict) -> int:
    lake: Path = c["lake"]
    lake.mkdir(parents=True, exist_ok=True)
    held = lock(lake, "deadman")
    if held is None:
        print("SKIP: another deadman holds the lock")
        return 5
    try:
        path, latest = latest_receipt(lake)
        started = parse_iso(latest.get("run_started_at", "")) if latest else None
        age_s = (utc_now() - started).total_seconds() if started else None
        plist = c["launchagents"] / f"{LABEL}.plist"
        tripped, why = deadman_verdict(latest, age_s, c["tolerance_s"], plist.is_file())
        last_verdict = latest.get("verdict", "?")
        last_run = latest.get("run_started_at", "?")
        print(f"deadman: {why}")
        print(f"deadman: newest receipt={path} last_run={last_run} "
              f"last_verdict={last_verdict}")
        if not tripped:
            return 0
        alert = page(c, "deadman",
                     f"⚫ H8772 Cologne census-check SILENT: {why}. "
                     f"Last tick {last_run} (verdict {last_verdict}). "
                     f"Lane {LABEL} · lake {lake}")
        if alert["deferred"]:
            return 3
        if alert["attempted"] and not alert["delivered"]:
            return 4
        return 1
    finally:
        held.close()
