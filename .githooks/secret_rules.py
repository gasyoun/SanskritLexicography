"""secret_rules.py — the pattern set and the credential heuristic (H8764).

Split out of secret_gate.py when the single travel file reached the estate's
5 000-token budget: the scanner has to stay one importable pair, and the rules
are the half that grows. `secret_gate.py` imports this module from its own
directory, so a repo copy is `.githooks/secret_gate.py` + `.githooks/secret_rules.py`.
The measured rationale for every clause is in Uprava tools/secret_gate/README.md.

_Dr. Mārcis Gasūns_
"""

from __future__ import annotations

import math
import re
from collections import Counter

# --- the token classes (a superset of tools/secret_sweep.py::TOKEN_CLASSES) ---
TOKEN_CLASSES = [
    ("pem", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("aws", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("aws-sts", re.compile(r"\bASIA[0-9A-Z]{16}\b")),          # temporary session credentials
    ("github", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,255}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,255}\b")),  # fine-grained PAT (default since 2023)
    ("google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
]

ASSIGN_RE = re.compile(
    r"(?<![A-Za-z0-9])([A-Za-z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD|PASSWD))"
    r"[A-Z_]*[\"']?\s*[=:]\s*[\"']?([A-Za-z0-9_\-/+=\.!@#$%&*]{20,})[\"']?", re.I)

PLACEHOLDER_PREFIXES = (
    "your", "changeme", "example", "placeholder", "xxx", "todo", "dummy",
    "redacted", "sample", "fake", "test",
)

BENIGN_KEY_SUFFIXES = ("_URL", "_URI", "_PATH", "_DIR", "_FILE", "_NAME", "_HOST",
                       "_ENV", "_CMD", "_EXE", "_KEY_ID", "_TYPE", "_HEADER", "_PATTERN")


CLASS_RES = (re.compile(r"[a-z]"), re.compile(r"[A-Z]"), re.compile(r"[0-9]"), re.compile(r"[^A-Za-z0-9]"))
HEX_LIKE_RE = re.compile(r"[0-9a-f]{24,}")
BASE32_RE = re.compile(r"[A-Z2-7]{32,}")
CREDENTIAL_KEY_RE = re.compile(r"(SECRET|TOKEN|PASSWORD|PASSWD|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|CREDENTIAL)")

BUILTIN_ALLOW = {
    "AKIAIOSFODNN7EXAMPLE",
    "AKIAI44QH8DHBEXAMPLE",
    "ghp_0000000000000000000000000000000000",
}


def shannon(s: str) -> float:
    if not s:
        return 0.0
    freq = Counter(s)
    return -sum(c / len(s) * math.log2(c / len(s)) for c in freq.values())


def mask(v: str) -> str:
    return v[:6] + "…(" + str(len(v)) + " ch)"


def non_literal(value: str) -> bool:
    """A path / shell ref / expression. '/' is allowed for base64 blobs."""
    if re.search(r"[\s<>{}()\[\]\"\\]", value):
        return True
    if re.search(r"[&%#!@$*]", value):
        return True
    if "/" not in value:
        return False
    return not (re.search(r"[a-z]", value) and re.search(r"[A-Z]", value)
                and re.search(r"[0-9]", value))


def looks_like_credential(key: str, value: str) -> bool:
    """A literal credential, or code that says TOKEN? Each clause removes a measured
    noise class (65 false positives -> 0)."""
    key_upper = key.upper()
    if key_upper.endswith(BENIGN_KEY_SUFFIXES):
        return False
    if not 24 <= len(value) <= 512:
        return False
    if value.startswith("$") or non_literal(value):
        return False
    if HEX_LIKE_RE.fullmatch(value) or BASE32_RE.fullmatch(value):
        # 32+ hex or base32: two character classes. Measured noise class: data files
        # carry `"key": "<64-hex>"` idempotency hashes, so the shortcut needs a key
        # name that actually promises a credential (not a bare KEY/ID/HASH field).
        return bool(CREDENTIAL_KEY_RE.search(key_upper))
    if re.fullmatch(r"[A-Z][A-Z0-9_]+", value):
        return False  # a CONSTANT_NAME, not a credential
    if shannon(value) < 4.0:
        return False
    if not re.search(r"[0-9]", value):
        return False  # measured: every remaining Sanskrit/module-path false positive had no digit
    return sum(1 for rx in CLASS_RES if rx.search(value)) >= 3


def scan_line(line: str) -> list[dict]:
    """Every secret-shaped candidate on ONE added line (masked)."""
    hits = []
    for cls, rx in TOKEN_CLASSES:
        for m in rx.finditer(line):
            value = m.group(0)
            if value in BUILTIN_ALLOW:
                continue
            hits.append({"class": cls, "match": mask(value)})
    for m in ASSIGN_RE.finditer(line):
        cand = m.group(2)
        if cand in BUILTIN_ALLOW:
            continue
        if cand.lower().startswith(PLACEHOLDER_PREFIXES):
            continue
        name = re.search(r"([A-Za-z0-9_]+)\s*[=:]\s*$", line[: m.start(2)])
        key_name = name.group(1) if name else m.group(1)
        if looks_like_credential(key_name, cand):
            hits.append({"class": "assign", "match": mask(cand) + " H=" + format(shannon(cand), ".2f")})
    return hits


