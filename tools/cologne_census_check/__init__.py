"""H8772 — scheduled `--check` canary for the Cologne entry census (v2).

Package layout (one concern per module, so the lane stays readable):

    pins.py      constants pinned to the shipped report — bump together
    config.py    CCC_* env seams and the production defaults
    util.py      clock, hashing, git helpers
    paging.py    the estate channel (Uprava uprava_alert.sh) + quiet hours
    parsing.py   `--check` stdout -> the evidence the receipt carries
    lake.py      receipts, keep-N rotation, newest receipt, single-instance lock
    runner.py    the tick
    deadman.py   silence, not failure

The CLI entry point lives one level up: `tools/cologne_census_check_lane.py`.
"""
