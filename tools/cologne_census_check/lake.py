"""H8772 — the receipt lake: paths, keep-N rotation, newest-receipt lookup, lock."""
from __future__ import annotations

import json
import os
from pathlib import Path

from cologne_census_check.util import iso, utc_now

if os.name == "nt":
    import msvcrt

    # msvcrt locks are mandatory byte ranges: lock one byte far past the end of
    # the file so the owner line at the start stays readable to other processes.
    _LOCK_OFFSET = 1 << 30

    def _lock_nb(fh) -> None:
        os.lseek(fh.fileno(), _LOCK_OFFSET, os.SEEK_SET)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
else:
    import fcntl

    def _lock_nb(fh) -> None:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)


def receipt_paths(lake: Path, stamp: str) -> tuple[Path, Path]:
    return lake / f"{stamp}.json", lake / f"{stamp}.receipt.txt"


def rotate(lake: Path, keep: int) -> list[str]:
    """keep-N rotation over <stamp>.json / <stamp>.receipt.txt pairs."""
    stamps = sorted({p.stem for p in lake.glob("2*.json")})
    dropped = []
    for stamp in (stamps[:-keep] if keep > 0 else stamps):
        for p in receipt_paths(lake, stamp):
            try:
                p.unlink()
                dropped.append(p.name)
            except OSError:
                pass
    return dropped


def latest_receipt(lake: Path) -> tuple[Path | None, dict]:
    for path in reversed(sorted(lake.glob("2*.json"))):
        try:
            return path, json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return None, {}


def lock(lake: Path, name: str):
    """Non-blocking exclusive lock; None when another instance holds it."""
    lock_path = lake / "_state" / f"{name}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = lock_path.open("a+")
    try:
        _lock_nb(fh)
    except OSError:
        fh.close()
        return None
    fh.seek(0)
    fh.truncate()
    fh.write(f"{os.getpid()} {iso(utc_now())}\n")
    fh.flush()
    return fh
