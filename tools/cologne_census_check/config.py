"""H8772 — runtime configuration, all of it overridable through CCC_* seams.

The seams exist for the bench and the controls only; a plist never sets one.
Defaults are the real production paths on the Mac launch box.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

from cologne_census_check.pins import (
    DEADMAN_TOLERANCE_S, KEEP, PIN_SHA, REPAGE_FLOOR_S,
)

HOME = Path.home()
REPO = Path(__file__).resolve().parents[2]
SCRIPT_REPO = REPO


def _env_path(name: str, default: Path) -> Path:
    raw = os.environ.get(name, "").strip()
    return Path(raw).expanduser() if raw else default


def cfg() -> dict:
    env = os.environ
    return {
        "repo": _env_path("CCC_REPO", SCRIPT_REPO),
        "clone": _env_path("CCC_CLONE", HOME / "Documents" / "GitHub" / "csl-orig"),
        "pin": env.get("CCC_PIN_SHA", "").strip() or PIN_SHA,
        "lake": _env_path("CCC_LAKE",
                          HOME / "DataLake" / "SanskritLexicography" / "census_check"),
        "wt_base": _env_path(
            "CCC_WT_BASE",
            HOME / "Documents" / "GitHub-worktrees" / "SanskritLexicography"),
        "launchagents": _env_path("CCC_LAUNCHAGENTS", HOME / "Library" / "LaunchAgents"),
        "alert": _env_path(
            "CCC_ALERT",
            HOME / "Documents" / "GitHub" / "Uprava" / "tools" / "uprava_alert.sh"),
        "python": env.get("CCC_PYTHON", "").strip() or sys.executable,
        "tolerance_s": int(env.get("CCC_TOLERANCE_S", DEADMAN_TOLERANCE_S)),
        "repage_s": int(env.get("CCC_REPAGE_S", REPAGE_FLOOR_S)),
        "utc_hour": int(env.get("CCC_UTC_HOUR", dt.datetime.now(dt.timezone.utc).hour)),
        "dry_run": env.get("CCC_DRY_RUN", "") not in ("", "0"),
        "no_page": env.get("CCC_NO_PAGE", "") not in ("", "0"),
        "keep": int(env.get("CCC_KEEP", KEEP)),
    }
