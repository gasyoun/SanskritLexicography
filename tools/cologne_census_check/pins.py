"""Constants pinned to the shipped census report (H8772).

`PIN_SHA`, `EXPECT_ROWS` and `EXPECT_GZIP_SHA256` describe ONE artifact:
`reports/cologne_entry_census.tsv.gz` as H7228 shipped it. A deliberate
re-derivation moves all three together with the file, in the same PR —
`tests/test_cologne_census_check_lane.py` goes red if only one moves.
"""

LABEL = "com.gasyoun.cologne-census-check"
DEADMAN_LABEL = "com.gasyoun.cologne-census-check-deadman"
HANDOFF = "H8772"
SCHEMA = "cologne_census_check_receipt/1"

# The csl-orig revision the shipped report was derived at (H7228 / PR #2541).
#
# MEASURED 02-12-2026 (H8772), not read off the handoff: the first complete
# canary run at the then-documented pin 55e8add produced 4,502,055 rows against
# the shipped 4,502,111 — exactly 57 short; and `--limit 15` on the clone
# attributes exactly 57 rows to the 15 `v02` commits between 55e8add and the
# clone HEAD cf53a42. Shipped = pin + 57 ⇒ the artifact was derived at cf53a42
# (2026-11-15), NOT at 55e8add (2026-09-26) as the handoff states. `--no-checkout`
# was ruled out as a cause in the same pass (identical --limit 50 output).
PIN_SHA = "cf53a4240ac83c8f7dfd275533ebd0a0639e6b57"
PIN_SHORT = PIN_SHA[:8]
REPORT_REL = "reports/cologne_entry_census.tsv.gz"
EXPECT_ROWS = 4502111
EXPECT_GZIP_SHA256 = "b0bb8181256be70a21cda1b493f5ba5d71dda66d1c5257a4752ca045e527e59a"

DEADMAN_TOLERANCE_S = 8 * 86400  # weekly cadence + 1 day of slack
REPAGE_FLOOR_S = 21600           # 6 h per purpose
AWARE_FROM_H, AWARE_TO_H = 6, 19  # UTC awake window of the estate channel
KEEP = 26                        # half a year of weekly receipts
