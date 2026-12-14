"""H8772 — parse the `--check` stdout into the evidence the receipt carries.

The canary's own stdout IS the evidence: four independent invariants, the fixed
10-row hand-spot-check sample, and the byte-identity line with the row count. A
parser that quietly returned empty fields would turn a red tick green, so every
field is either extracted or left explicitly empty (`None` / `""`) — never
defaulted to a passing value.
"""
from __future__ import annotations

import hashlib
import re

RE_PAIRS = re.compile(
    r"^1\. distinct \(dict,L\) pairs: (\d+) \(v1 \d+, delta ([+-]\d+)\) (\w+)$")
RE_ADD19 = re.compile(
    r"^2\. 2019 additions: (\d+) \(v1 \d+, delta ([+-]\d+)\) (\w+)$")
RE_YEARS = re.compile(r"^3\. per-year commits: (\S+) \((?:v1|v2) (\S+)\) (\w+)(?: (.*))?$")
RE_RESID = re.compile(
    r"^4\. residual: (\d+) preamble lines = ([\d.]+)% of entry added "
    r"lines \(([\d.]+)% on the v1 row denominator\) (\w+)")
RE_SAMPLE = re.compile(r"^   (\d{4})\t")
RE_PASS = re.compile(
    r"^check PASS: (.*) byte-identical on re-run \((\d+) rows\)$")
RE_FAIL = re.compile(r"CHECK FAIL: (.*)$", re.S)


def parse_check_stdout(text: str) -> dict:
    """Extract the four invariants, the 10-row sample, the verdict and row count."""
    info = {
        "pairs": None, "pairs_delta": None, "pairs_verdict": "",
        "add_2019": None, "add_2019_delta": None, "add_2019_verdict": "",
        "per_year_commits": "", "per_year_baseline": "", "per_year_verdict": "",
        "residual_lines": None, "residual_pct": None, "residual_row_pct": None,
        "residual_verdict": "", "invariants_all_pass": False,
        "sample_rows": [], "sample_digest": "",
        "check_pass": False, "row_count": None, "check_fail_reason": "",
    }
    sample: list[str] = []
    in_sample = False
    for line in text.splitlines():
        m = RE_PAIRS.match(line)
        if m:
            info["pairs"] = int(m.group(1))
            info["pairs_delta"] = int(m.group(2))
            info["pairs_verdict"] = m.group(3)
            continue
        m = RE_ADD19.match(line)
        if m:
            info["add_2019"] = int(m.group(1))
            info["add_2019_delta"] = int(m.group(2))
            info["add_2019_verdict"] = m.group(3)
            continue
        m = RE_YEARS.match(line)
        if m:
            info["per_year_commits"], info["per_year_baseline"] = m.group(1), m.group(2)
            info["per_year_verdict"] = m.group(3)
            continue
        m = RE_RESID.match(line)
        if m:
            info["residual_lines"] = int(m.group(1))
            info["residual_pct"] = float(m.group(2))
            info["residual_row_pct"] = float(m.group(3))
            info["residual_verdict"] = m.group(4)
            continue
        if line.startswith("5. hand spot-check sample"):
            in_sample = True
            continue
        if in_sample:
            if RE_SAMPLE.match(line):
                sample.append(line.strip())
                continue
            if "dc_year" in line and "dict" in line:
                continue          # the sample's own header row
            if line.strip():
                in_sample = False
        m = RE_PASS.match(line)
        if m:
            info["check_pass"] = True
            info["row_count"] = int(m.group(2))
            info["report_path"] = m.group(1)
            continue
        m = RE_FAIL.search(line)
        if m:
            info["check_fail_reason"] = " ".join(m.group(1).split())
    info["sample_rows"] = sample
    info["sample_digest"] = hashlib.sha256(
        "\n".join(sample).encode("utf-8")).hexdigest()
    info["invariants_all_pass"] = all(
        v == "PASS" for v in (info["pairs_verdict"], info["add_2019_verdict"],
                              info["per_year_verdict"], info["residual_verdict"]))
    return info
