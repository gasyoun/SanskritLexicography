#!/usr/bin/env python3
"""secret_gate.py — stdlib secret gate for git hooks and CI (H8764, stdlib only).

The gate judges the CHANGE, not the repository: a hook must decide whether the
bytes about to leave the machine carry a credential, while a whole-tree scan
re-litigates every verified fixture in the history (H8764 mission).

Patterns are the four token classes and the entropy rule of
``Uprava/tools/secret_sweep.py`` (the estate's Track D scanner). The gate is a
copy that travels into every repo, so parity with that scanner is asserted by
``tests/test_secret_gate.py`` instead of a shared import (secret_sweep depends
on the Uprava-only ``pyfloor``/``_msk`` chain).

Modes:
    --staged              pre-commit: scan `git diff --cached`
    --pushed              pre-push: read refs from stdin, scan each pushed range
    --range A..B          CI / one-off: scan one explicit range
    --all-files           CI fallback (first push, no base): scan the working tree

Exit codes (stable contract):
    0  clean            — nothing secret-shaped in the scanned additions
    1  BLOCKED          — at least one secret-shaped addition (fail-closed)
    2  usage / scanner  — the gate could not judge; a hook must treat it as BLOCKED

Hits are reported MASKED (first 6 chars + length): the gate never echoes a
candidate value into a terminal, a CI log or a chat.

_Dr. Mārcis Gasūns_
"""

from __future__ import annotations

import argparse
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

GATE_VERSION = "1.0.0"
MARKER = "secret_gate.py"

# --- the four token classes (parity: tools/secret_sweep.py::TOKEN_CLASSES) ---
TOKEN_CLASSES = [
    ("pem", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("aws", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,255}\b")),
    ("google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
]

ASSIGN_RE = re.compile(
    r"(?<![A-Za-z0-9])(KEY|SECRET|TOKEN|PASSWORD|PASSWD|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY)"
    r"[A-Z_]*\s*[=:]\s*[\"']?([A-Za-z0-9_\-/+=\.!@#$%&*]{20,})[\"']?", re.I)

PLACEHOLDER_PREFIXES = (
    "your", "changeme", "example", "placeholder", "xxx", "todo", "dummy",
    "redacted", "sample", "fake", "test",
)

#: Key names whose value is never a credential (a URL, a path, an env var name).
BENIGN_KEY_SUFFIXES = (
    "_URL", "_URI", "_PATH", "_DIR", "_FILE", "_NAME", "_HOST", "_ENV",
    "_CMD", "_EXE", "_KEY_ID", "_TYPE", "_HEADER", "_PATTERN",
)

#: A literal credential lives in a base64/hex/urlsafe alphabet. Measured on 01-12-2026:
#: everything outside it that the naive rule still flagged was a path, a module name
#: (`urllib.parse.quote_plus`) or Sanskrit transliteration (`aMSaBAgAH&2`).
NON_LITERAL_RE = re.compile(r"[^A-Za-z0-9_\-+=]")

CLASS_RES = (re.compile(r"[a-z]"), re.compile(r"[A-Z]"), re.compile(r"[0-9]"), re.compile(r"[^A-Za-z0-9]"))

#: Documented example values that must not block a push (AWS's own sample key,
#: the fixture corpus of the 26-08 sweep, and GitHub's documented token sample).
BUILTIN_ALLOW = {
    "AKIAIOSFODNN7EXAMPLE",
    "AKIAI44QH8DHBEXAMPLE",
    "ghp_0000000000000000000000000000000000",
}

EXCLUDE_DIR_NAMES = {
    ".git", "node_modules", "vendor", "vendors", "vendored",
    "tests", "test", "fixtures", "fixture", "testdata", "test_data",
    "__snapshots__", "__pycache__", ".venv", "venv", "dist", "build",
    ".tox", ".mypy_cache", ".pytest_cache", "coverage",
}

ZERO_SHA = "0" * 40
MAX_TREE_BYTES = 2_000_000


def shannon(s: str) -> float:
    if not s:
        return 0.0
    freq = Counter(s)
    return -sum(c / len(s) * math.log2(c / len(s)) for c in freq.values())


def mask(v: str) -> str:
    return v[:6] + "…(" + str(len(v)) + " ch)"


def load_ignore(root: Path) -> list[str]:
    """`.secret-gate-ignore` — one reviewed glob per line, `#` comments."""
    path = root / ".secret-gate-ignore"
    if not path.is_file():
        return []
    patterns = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    except OSError:
        return []
    return patterns


def ignored(path: str, patterns: list[str]) -> bool:
    from fnmatch import fnmatch

    for pat in patterns:
        if fnmatch(path, pat) or path.startswith(pat.rstrip("/") + "/"):
            return True
    return False


def is_excluded_path(path: str) -> bool:
    """Fixture/test/bulk paths: the same standoff the Track D scanner already uses.

    A credential committed inside a test fixture is a documented fixture (the estate's
    26-08 sweep counted three such echoes); scanning them would train everyone to write
    `--no-verify`, and a gate people bypass protects nothing.
    """
    parts = Path(path).parts[:-1]
    if any(part in EXCLUDE_DIR_NAMES for part in parts):
        return True
    name = Path(path).name
    return name.startswith("test_") or name.endswith(("_test.py", "_test.go", ".min.js"))


def looks_like_credential(key: str, value: str) -> bool:
    """Is this `NAME=value` pair a literal credential, or code that merely says TOKEN?

    Measured on the Uprava tree on 01-12-2026: the naive entropy rule alone flagged 65
    ordinary lines (`ORG_EXECUTABLE_KEY = "…"`, `$HOME/…`, `urllib.request…`), i.e. a gate
    nobody would keep installed. Each clause below removes one measured noise class.
    """
    key_upper = key.upper()
    if key_upper.endswith(BENIGN_KEY_SUFFIXES):
        return False
    if not 24 <= len(value) <= 512:
        return False
    if NON_LITERAL_RE.search(value) or value.startswith("$"):
        return False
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


DIFF_FILE_RE = re.compile(r"^diff --git a/(.+?) b/(.+?)$")
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")


def scan_diff(text: str, patterns: list[str]) -> list[dict]:
    """Added lines only: removed lines cannot leak anything new."""
    findings = []
    cur_file, cur_line = None, 0
    for line in text.splitlines():
        m = DIFF_FILE_RE.match(line)
        if m:
            cur_file, cur_line = m.group(2), 0
            continue
        hm = HUNK_RE.match(line)
        if hm:
            cur_line = int(hm.group(1))
            continue
        if cur_file is None or not line.startswith("+") or line.startswith("+++"):
            continue
        if not ignored(cur_file, patterns) and not is_excluded_path(cur_file):
            for h in scan_line(line[1:]):
                findings.append({"file": cur_file, "line": cur_line, **h})
        cur_line += 1
    return findings


def scan_tree(root: Path, patterns: list[str], max_bytes: int = MAX_TREE_BYTES) -> list[dict]:
    findings = []
    for path in root.rglob("*"):
        try:
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in EXCLUDE_DIR_NAMES for part in rel.parts[:-1]):
                continue
            if path.name == MARKER or is_excluded_path(str(rel)):
                continue  # the gate's own patterns and fixture paths are not findings
            if ignored(str(rel), patterns) or path.stat().st_size > max_bytes:
                continue
            with open(path, "rb") as fh:
                if b"\x00" in fh.read(4096):
                    continue  # binary
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for h in scan_line(line):
                findings.append({"file": str(rel), "line": i, **h})
    return findings


def git(*args: str, cwd: Path | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd) if cwd else None,
                          capture_output=True, text=True, input=stdin, check=False)


def repo_root() -> Path:
    out = git("rev-parse", "--show-toplevel")
    if out.returncode != 0:
        raise SystemExit(2)
    return Path(out.stdout.strip())


def diff_for_range(repo: Path, spec: str) -> str:
    out = git("diff", "--no-color", "--unified=0", "--diff-filter=AM", spec, cwd=repo)
    if out.returncode != 0:
        raise RuntimeError(f"git diff {spec}: {out.stderr.strip()[:200]}")
    return out.stdout


def pushed_ranges(repo: Path, stdin_text: str) -> list[tuple[str, str]]:
    """(label, diff-spec) per pushed ref; new branches scan what no remote has."""
    ranges = []
    for line in stdin_text.splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        local_ref, local_sha, remote_ref, remote_sha = parts
        if local_sha == ZERO_SHA:
            continue  # deleting a branch pushes nothing
        if remote_sha != ZERO_SHA:
            ranges.append((local_ref, f"{remote_sha}..{local_sha}"))
            continue
        base = git("merge-base", local_sha, "origin/HEAD", cwd=repo)
        if base.returncode == 0 and base.stdout.strip():
            ranges.append((local_ref, f"{base.stdout.strip()}..{local_sha}"))
        else:
            ranges.append((local_ref, f"{local_sha} --not --remotes"))
    return ranges


def report(findings: list[dict], context: str) -> int:
    if not findings:
        print(f"secret-gate v{GATE_VERSION}: clean ({context})")
        return 0
    print(f"secret-gate v{GATE_VERSION}: BLOCKED — {len(findings)} secret-shaped addition(s) ({context})",
          file=sys.stderr)
    for f in findings[:50]:
        print(f"  {f['file']}:{f['line']}  {f['class']}  {f['match']}", file=sys.stderr)
    if len(findings) > 50:
        print(f"  … {len(findings) - 50} more", file=sys.stderr)
    print("  Values are masked on purpose. If this is a fixture, add a reviewed glob to "
          ".secret-gate-ignore; if it is a credential, rotate it first (D3) — "
          "removing the commit does not un-leak it.", file=sys.stderr)
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="secret_gate.py", description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="scan `git diff --cached`")
    mode.add_argument("--pushed", action="store_true", help="scan the refs a pre-push hook receives on stdin")
    mode.add_argument("--range", help="scan an explicit range, e.g. abc123..def456")
    mode.add_argument("--all-files", action="store_true", help="scan the working tree (CI fallback)")
    ap.add_argument("--root", default=None, help="repo root (default: git rev-parse --show-toplevel)")
    ap.add_argument("--quiet", action="store_true", help="print nothing on a clean verdict")
    args = ap.parse_args(argv)

    try:
        repo = Path(args.root).resolve() if args.root else repo_root()
        patterns = load_ignore(repo)
        if args.staged:
            findings = scan_diff(diff_for_range(repo, "--cached"), patterns)
            return report(findings, "staged")
        if args.pushed:
            stdin_text = sys.stdin.read() if not sys.stdin.isatty() else ""
            findings = []
            for label, spec in pushed_ranges(repo, stdin_text):
                findings.extend(scan_diff(diff_for_range(repo, spec), patterns))
            return report(findings, "pre-push")
        if args.range:
            findings = scan_diff(diff_for_range(repo, args.range), patterns)
            return report(findings, args.range)
        findings = scan_tree(repo, patterns)
        return report(findings, f"working tree {repo}")
    except (RuntimeError, OSError) as exc:
        print(f"secret-gate: cannot judge — {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
