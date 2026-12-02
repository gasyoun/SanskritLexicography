"""H8772 — paging through the estate channel, with the estate's quiet hours.

The channel is Uprava `tools/uprava_alert.sh` («Вестник», bot @samskrte_bot →
«Отдел заботы», MG 23-11-2026). This lane invents no bot, no chat and no
transport: it shells the ONE channel and keeps its delivery receipts in that
channel's own ledger (`~/.local/state/uprava/uprava_alert.jsonl`).

Quiet-hours contract inherited from the disk-safety lanes: awake 06–19 UTC,
deferral is logged (never silently dropped), and a per-purpose re-page floor
stops a broken lane from becoming a pager storm.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from cologne_census_check.pins import AWARE_FROM_H, AWARE_TO_H


def awake(utc_hour: int) -> bool:
    return AWARE_FROM_H <= utc_hour < AWARE_TO_H


def _repage_state(lake: Path) -> Path:
    p = lake / "_state" / "repage.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _read_repage(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def page(c: dict, purpose: str, text: str) -> dict:
    """Deliver one page, honouring quiet hours and the re-page floor.

    Returns a dict recorded verbatim in the receipt: attempted / delivered /
    deferred / rc / reason. Never raises — the caller's verdict stands.
    """
    out = {"purpose": purpose, "attempted": False, "delivered": False,
           "deferred": False, "rc": None, "reason": ""}
    if c["no_page"]:
        out["reason"] = "CCC_NO_PAGE"
        return out
    if not awake(c["utc_hour"]):
        out["deferred"] = True
        out["reason"] = (f"quiet-hours (UTC hour {c['utc_hour']} outside "
                         f"{AWARE_FROM_H}-{AWARE_TO_H - 1})")
        print(f"PAGE-DEFER {purpose}: {out['reason']}")
        return out

    state_path = _repage_state(c["lake"])
    state = _read_repage(state_path)
    since = time.time() - float(state.get(purpose, 0) or 0)
    if since < c["repage_s"]:
        out["reason"] = f"repage-floor ({int(since)}s < {c['repage_s']}s)"
        print(f"PAGE-SUPPRESSED {purpose}: {out['reason']}")
        return out

    out["attempted"] = True
    if c["dry_run"]:
        out["reason"] = "dry-run"
        print(f"PAGE-DRY-RUN {purpose}: {text}")
        return out

    try:
        proc = subprocess.run(["/bin/bash", str(c["alert"]), text],
                              capture_output=True, text=True, timeout=180)
        out["rc"] = proc.returncode
        out["delivered"] = proc.returncode == 0
        tail = (proc.stdout or proc.stderr or "").strip().splitlines()
        out["reason"] = tail[-1] if tail else ""
    except (OSError, subprocess.SubprocessError) as exc:  # fail loud, never silent
        out["rc"] = -1
        out["reason"] = f"{type(exc).__name__}: {exc}"

    if out["delivered"]:
        state[purpose] = int(time.time())
        state_path.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n",
                              encoding="utf-8")
        print(f"PAGE-SENT {purpose}")
    else:
        print(f"PAGE-FAILED {purpose}: rc={out['rc']} {out['reason']}", file=sys.stderr)
    return out
